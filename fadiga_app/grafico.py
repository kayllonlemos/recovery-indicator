"""Gráfico cartesiano da janela de recuperação (matplotlib), independente do Tkinter."""
from __future__ import annotations

from matplotlib.figure import Figure

from .models import Resultado
from .services import CalculadoraRecuperacao

COR_MPS = "#2b7de9"
COR_FADIGA = "#e8833a"
COR_IDEAL = "#2e9e5b"
COR_AGORA = "#c0392b"


class GraficoRecuperacao:
    """Desenha, em uma ``Figure``, as curvas de síntese proteica e fadiga residual."""

    def __init__(self, calculadora: CalculadoraRecuperacao, figura: Figure | None = None) -> None:
        self.calc = calculadora
        self.fig = figura or Figure(figsize=(6.6, 4.3), dpi=100, constrained_layout=True)

    def desenhar(self, r: Resultado) -> Figure:
        c = self.calc.curvas(r)
        e, p = r.entrada, self.calc.p
        self.fig.clear()
        ax = self.fig.add_subplot(111)

        ax.plot(c["t"], c["mps"], color=COR_MPS, lw=2.2,
                label="Síntese proteica elevada (janela anabólica)")
        ax.plot(c["t_fadiga"], c["fadiga"], color=COR_FADIGA, lw=2.2,
                label="Fadiga residual estimada")
        ax.axhline(p.limiar_pronto * 10, color=COR_FADIGA, ls=":", lw=1,
                   label=f"Limiar de prontidão (fadiga ≤ {p.limiar_pronto:.0f}/10)")
        ax.axvline(r.janela_anabolica, color=COR_MPS, ls=":", lw=1)
        ax.axvspan(r.t_ideal, c["t"][-1], color=COR_IDEAL, alpha=0.15,
                   label="Janela ideal para novo estímulo")
        ax.axvline(r.t_ideal, color=COR_IDEAL, ls="--", lw=2)
        ax.scatter([e.horas], [e.fadiga * 10], color=COR_AGORA, zorder=5, s=55,
                   label="Agora (sua medição)")
        ax.annotate(f"Ideal: {r.t_ideal:.0f} h", xy=(r.t_ideal, 45), xytext=(-6, 0),
                    textcoords="offset points", ha="right", va="center",
                    color=COR_IDEAL, fontweight="bold")

        ax.set_xlim(0, c["t"][-1])
        ax.set_ylim(0, 105)
        ax.set_xlabel("Horas desde o treino")
        ax.set_ylabel("Nível (% do pico)")
        ax.set_title(f"Recuperação – {e.grupo.rotulo}")
        ax.grid(alpha=0.25)
        ax.legend(loc="upper right", fontsize=8, framealpha=0.9)

        topo = ax.secondary_xaxis("top", functions=(lambda h: h / 24.0, lambda d: d * 24.0))
        topo.set_xlabel("Dias", fontsize=8)
        topo.tick_params(labelsize=8)
        return self.fig

    def salvar_png(self, caminho: str) -> None:
        self.fig.savefig(caminho, dpi=150)
