"""Regras de negócio: modelo de recuperação muscular (sem dependência de UI)."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .models import Entrada, Resultado


@dataclass(frozen=True)
class ParametrosModelo:
    """Constantes do modelo, concentradas para fácil ajuste/calibração."""

    limiar_pronto: float = 2.0     # fadiga (0–10) abaixo da qual o músculo está "pronto"
    mps_residual: float = 0.10     # fração do pico de MPS considerada "encerrada"
    janela_min: float = 24.0
    janela_max: float = 96.0
    passo_h: float = 0.5           # resolução da curva


class CalculadoraRecuperacao:
    """Estima quando um grupo muscular pode receber um novo estímulo.

    Modelo (resumo; detalhes e referências no README):
      * Síntese proteica (MPS) elevada decai de 100% a ``mps_residual`` ao longo
        da *janela anabólica*  ->  MPS(t) = 100 * mps_residual^(t / janela).
      * Fadiga percebida decai exponencialmente com meia-vida própria
        ->  F(t) = F_agora * 0.5^((t - t_agora) / meia_vida).
      * Janela e meia-vida são escaladas por nível, grupo muscular, volume,
        proximidade da falha e qualidade de recuperação.
      * Momento ideal = max(fadiga abaixo do limiar, fim da janela anabólica).
    """

    def __init__(self, parametros: ParametrosModelo | None = None) -> None:
        self.p = parametros or ParametrosModelo()

    # ---- fatores multiplicativos -------------------------------------------------
    @staticmethod
    def fator_volume(series: int) -> float:
        """Mais séries -> mais dano/fadiga. +4% por série acima de 8 (limitado)."""
        return min(1.4, max(0.8, 1.0 + 0.04 * (series - 8)))

    @staticmethod
    def fator_esforco(rir: int) -> float:
        """Treino mais próximo da falha tende a exigir mais recuperação."""
        return {0: 1.15, 1: 1.08, 2: 1.00, 3: 0.93}.get(rir, 0.88)

    # ---- cálculo principal -------------------------------------------------------
    def calcular(self, e: Entrada) -> Resultado:
        fatores = {
            "Grupo muscular": e.grupo.fator,
            "Volume (séries)": self.fator_volume(e.series),
            "Proximidade da falha": self.fator_esforco(e.rir),
            "Sono / alimentação": e.recuperacao.fator,
        }
        mult = math.prod(fatores.values())

        janela = min(self.p.janela_max, max(self.p.janela_min, e.nivel.janela_mps_h * mult))
        meia_vida = e.nivel.meia_vida_h * mult

        if e.fadiga <= self.p.limiar_pronto:
            t_pronto = e.horas
        else:
            t_pronto = e.horas + meia_vida * math.log2(e.fadiga / self.p.limiar_pronto)

        t_ideal = max(t_pronto, janela)
        restantes = max(0.0, t_ideal - e.horas)
        apos_janela = max(0.0, e.horas - janela) if restantes == 0 else 0.0

        ciclo = t_ideal if e.fadiga > self.p.limiar_pronto else janela
        freq = min(7.0, 168.0 / max(ciclo, 24.0))

        r = Resultado(
            entrada=e,
            janela_anabolica=janela,
            meia_vida_fadiga=meia_vida,
            t_pronto=t_pronto,
            t_ideal=t_ideal,
            horas_restantes=restantes,
            horas_apos_janela=apos_janela,
            frequencia_semanal=freq,
            fatores=fatores,
        )
        r.recomendacoes = self._recomendacoes(r)
        return r

    # ---- curvas para o gráfico ---------------------------------------------------
    def curvas(self, r: Resultado) -> dict[str, list[float]]:
        e, p = r.entrada, self.p
        horizonte = max(96.0, math.ceil(max(r.t_ideal, e.horas) * 1.25 / 12.0) * 12.0)
        n = int(horizonte / p.passo_h) + 1
        t = [i * p.passo_h for i in range(n)]
        mps = [100.0 * (p.mps_residual ** (x / r.janela_anabolica)) for x in t]
        t_f = [x for x in t if x >= e.horas]
        fad = [e.fadiga * 10.0 * 0.5 ** ((x - e.horas) / r.meia_vida_fadiga) for x in t_f]
        return {"t": t, "mps": mps, "t_fadiga": t_f, "fadiga": fad}

    # ---- texto para treinadores e alunos ----------------------------------------
    def _recomendacoes(self, r: Resultado) -> list[str]:
        e, msgs = r.entrada, []
        if r.horas_restantes > 0:
            if r.pronto_para_treinar:
                msgs.append(
                    "A fadiga já permite treinar, mas a janela anabólica ainda está ativa: "
                    "treinar agora é viável; esperar até o ponto ideal maximiza a recuperação."
                )
            else:
                msgs.append(
                    f"Aguarde cerca de {r.horas_restantes:.0f} h: antes disso a fadiga "
                    "residual tende a reduzir desempenho e qualidade do estímulo."
                )
        elif r.horas_apos_janela > 6:
            msgs.append(
                f"A janela anabólica encerrou há ~{r.horas_apos_janela:.0f} h e a fadiga está baixa: "
                "cada hora extra de espera é estímulo desperdiçado. Treine este grupo."
            )
        else:
            msgs.append("Músculo recuperado e dentro da janela ideal: bom momento para um novo estímulo.")

        if r.frequencia_semanal < 2.0:
            msgs.append(
                "Frequência estimada < 2x/semana. Revisões indicam que treinar cada grupo "
                "≥2x/semana tende a favorecer hipertrofia (com volume semanal equiparado). "
                "Considere dividir o volume em 2 sessões ou deixar 2–3 RIR."
            )
        elif r.frequencia_semanal >= 3.0:
            msgs.append("Perfil permite alta frequência (≥3x/semana) para este grupo, desde que o volume total seja controlado.")

        if e.fadiga >= 7:
            msgs.append("Fadiga muito alta: reavalie volume e proximidade da falha na próxima sessão (ex.: 2–3 RIR).")
        if e.rir == 0 and e.series >= 12:
            msgs.append("Muitas séries na falha elevam fadiga sem ganho proporcional de hipertrofia; considere reduzir.")
        if e.recuperacao.fator > 1.0:
            msgs.append("Sono/alimentação ruins alongam a recuperação: melhorar isso costuma reduzir o tempo de espera.")
        msgs.append(
            "Lembrete: dor/fadiga percebida não é medida direta de hipertrofia; use a estimativa "
            "como guia e ajuste pelo desempenho real (cargas e repetições)."
        )
        return msgs
