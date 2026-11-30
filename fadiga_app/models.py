"""Modelos de domínio: enums de parâmetros e dataclasses de entrada/saída."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class GrupoMuscular(Enum):
    """Grupos musculares com fator de recuperação relativo (1.0 = referência).

    Valores >1 recuperam mais devagar; <1, mais rápido. São aproximações
    heurísticas (ver README), ajustáveis neste ponto único.
    """

    PEITORAL = ("Peitoral", 1.05)
    DORSAIS = ("Dorsais", 1.10)
    OMBROS = ("Ombros", 0.90)
    BICEPS = ("Bíceps", 0.90)
    TRICEPS = ("Tríceps", 0.90)
    QUADRICEPS = ("Quadríceps", 1.15)
    POSTERIORES = ("Posteriores de coxa", 1.15)
    GLUTEOS = ("Glúteos", 1.05)
    PANTURRILHAS = ("Panturrilhas", 0.85)
    ABDOMEN = ("Abdômen", 0.80)

    def __init__(self, rotulo: str, fator: float) -> None:
        self.rotulo = rotulo
        self.fator = fator


class Nivel(Enum):
    """Nível de treino: (rótulo, janela anabólica base em h, meia-vida da fadiga em h)."""

    INICIANTE = ("Iniciante (< 1 ano)", 56.0, 30.0)
    INTERMEDIARIO = ("Intermediário (1–3 anos)", 44.0, 24.0)
    AVANCADO = ("Avançado (> 3 anos)", 36.0, 20.0)

    def __init__(self, rotulo: str, janela_mps_h: float, meia_vida_h: float) -> None:
        self.rotulo = rotulo
        self.janela_mps_h = janela_mps_h
        self.meia_vida_h = meia_vida_h


class Recuperacao(Enum):
    """Qualidade geral de recuperação (sono, alimentação, estresse)."""

    RUIM = ("Ruim (pouco sono / pouca proteína)", 1.15)
    NORMAL = ("Normal", 1.00)
    BOA = ("Boa (sono e alimentação em dia)", 0.95)

    def __init__(self, rotulo: str, fator: float) -> None:
        self.rotulo = rotulo
        self.fator = fator


@dataclass(frozen=True)
class Entrada:
    """Dados informados pelo usuário sobre a última sessão do grupo muscular."""

    grupo: GrupoMuscular
    nivel: Nivel
    series: int            # séries diretas do grupo na sessão
    rir: int               # repetições em reserva na última série (0 = falha)
    fadiga: float          # fadiga percebida agora, escala 0–10
    horas: float           # horas desde o fim do treino
    recuperacao: Recuperacao = Recuperacao.NORMAL

    def __post_init__(self) -> None:
        if not 1 <= self.series <= 40:
            raise ValueError("Séries deve estar entre 1 e 40.")
        if not 0 <= self.rir <= 6:
            raise ValueError("RIR deve estar entre 0 e 6.")
        if not 0 <= self.fadiga <= 10:
            raise ValueError("Fadiga deve estar entre 0 e 10.")
        if not 0 <= self.horas <= 240:
            raise ValueError("Horas desde o treino deve estar entre 0 e 240.")


@dataclass
class Resultado:
    """Saída do modelo. Todos os tempos em horas desde o fim do treino."""

    entrada: Entrada
    janela_anabolica: float       # quando a síntese proteica volta perto do basal
    meia_vida_fadiga: float
    t_pronto: float               # quando a fadiga cai abaixo do limiar
    t_ideal: float                # max(pronto, fim da janela anabólica)
    horas_restantes: float        # t_ideal - agora (>= 0)
    horas_apos_janela: float      # tempo "perdido" além da janela, se já pronto
    frequencia_semanal: float
    fatores: dict[str, float] = field(default_factory=dict)
    recomendacoes: list[str] = field(default_factory=list)

    @property
    def pronto_para_treinar(self) -> bool:
        return self.entrada.horas >= self.t_pronto

    @property
    def status(self) -> str:
        if self.horas_restantes <= 0:
            return "Pronto agora"
        if self.pronto_para_treinar:
            return "Já dá para treinar (janela anabólica ainda ativa)"
        return "Em recuperação"
