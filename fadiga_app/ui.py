"""Interface Tkinter: calculadora (com gráfico ao vivo) e painel de grupos musculares."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402

from .grafico import GraficoRecuperacao  # noqa: E402
from .models import Entrada, GrupoMuscular, Nivel, Recuperacao, Resultado  # noqa: E402
from .repository import RepositorioCheckins  # noqa: E402
from .services import CalculadoraRecuperacao  # noqa: E402

DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def fmt_horas(h: float) -> str:
    h = max(0.0, h)
    dias, resto = divmod(round(h), 24)
    return f"{round(h)} h" + (f" ({dias}d {resto}h)" if dias else "")


def fmt_data(d: datetime) -> str:
    return f"{DIAS[d.weekday()]} {d:%d/%m %H:%M}"


class TelaCalculadora(ttk.Frame):
    """Formulário de entrada + gráfico + resumo, recalculados a cada alteração."""

    RIRS = {"0 (falha)": 0, "1": 1, "2": 2, "3": 3, "4+": 4}

    def __init__(self, master: tk.Misc, calculadora: CalculadoraRecuperacao,
                 repositorio: RepositorioCheckins, ao_salvar=None) -> None:
        super().__init__(master, padding=8)
        self.calc, self.repo, self.ao_salvar = calculadora, repositorio, ao_salvar
        self.grafico = GraficoRecuperacao(calculadora)
        self.resultado: Resultado | None = None
        self._montar()
        self._recalcular()

    # ---- construção da tela -------------------------------------------------------
    def _montar(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        form = ttk.LabelFrame(self, text="Última sessão", padding=10)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 8))

        self.v_grupo = tk.StringVar(value=GrupoMuscular.QUADRICEPS.rotulo)
        self.v_nivel = tk.StringVar(value=Nivel.INTERMEDIARIO.rotulo)
        self.v_series = tk.StringVar(value="10")
        self.v_rir = tk.StringVar(value="1")
        self.v_horas = tk.StringVar(value="24")
        self.v_rec = tk.StringVar(value=Recuperacao.NORMAL.rotulo)
        self.v_fadiga = tk.IntVar(value=6)

        self._combo(form, 0, "Grupo muscular", self.v_grupo, [g.rotulo for g in GrupoMuscular])
        self._combo(form, 1, "Nível de treino", self.v_nivel, [n.rotulo for n in Nivel])
        self._spin(form, 2, "Séries do grupo na sessão", self.v_series, 1, 40)
        self._combo(form, 3, "Repetições em reserva (RIR)", self.v_rir, list(self.RIRS))
        self._spin(form, 4, "Horas desde o treino", self.v_horas, 0, 240)
        self._combo(form, 5, "Sono / alimentação", self.v_rec, [r.rotulo for r in Recuperacao])

        ttk.Label(form, text="Fadiga percebida agora (0–10)").grid(row=12, column=0, sticky="w", pady=(10, 0))
        ttk.Label(form, text="0 = recuperado · 10 = exausto/muita dor",
                  foreground="#666").grid(row=13, column=0, sticky="w")
        escala = tk.Scale(form, from_=0, to=10, orient="horizontal", variable=self.v_fadiga,
                          length=230, tickinterval=2, showvalue=True)
        escala.grid(row=14, column=0, sticky="ew")

        botoes = ttk.Frame(form)
        botoes.grid(row=15, column=0, pady=(14, 0), sticky="ew")
        ttk.Button(botoes, text="Salvar no painel", command=self._salvar).pack(fill="x")
        ttk.Button(botoes, text="Exportar gráfico (PNG)", command=self._exportar).pack(fill="x", pady=(6, 0))

        for var in (self.v_grupo, self.v_nivel, self.v_series, self.v_rir, self.v_horas,
                    self.v_rec, self.v_fadiga):
            var.trace_add("write", lambda *_: self._recalcular())

        direita = ttk.Frame(self)
        direita.grid(row=0, column=1, sticky="nsew")
        direita.columnconfigure(0, weight=1)
        direita.rowconfigure(0, weight=3)
        direita.rowconfigure(2, weight=2)

        self.canvas = FigureCanvasTkAgg(self.grafico.fig, master=direita)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        cartoes = ttk.Frame(direita)
        cartoes.grid(row=1, column=0, sticky="ew", pady=6)
        self.lbl_status = self._cartao(cartoes, 0, "Status")
        self.lbl_ideal = self._cartao(cartoes, 1, "Próximo estímulo ideal")
        self.lbl_janela = self._cartao(cartoes, 2, "Janela anabólica termina")
        self.lbl_freq = self._cartao(cartoes, 3, "Frequência estimada")

        self.txt = tk.Text(direita, height=8, wrap="word", relief="flat", background="#f6f6f6",
                           padx=8, pady=6, font=("Segoe UI", 9))
        self.txt.grid(row=2, column=0, sticky="nsew")

    @staticmethod
    def _combo(pai, linha, texto, var, valores) -> None:
        ttk.Label(pai, text=texto).grid(row=linha * 2, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(pai, textvariable=var, values=valores, state="readonly", width=34).grid(
            row=linha * 2 + 1, column=0, sticky="ew")

    @staticmethod
    def _spin(pai, linha, texto, var, minimo, maximo) -> None:
        ttk.Label(pai, text=texto).grid(row=linha * 2, column=0, sticky="w", pady=(8, 0))
        ttk.Spinbox(pai, textvariable=var, from_=minimo, to=maximo, width=10).grid(
            row=linha * 2 + 1, column=0, sticky="w")

    @staticmethod
    def _cartao(pai, coluna, titulo) -> ttk.Label:
        pai.columnconfigure(coluna, weight=1, uniform="c")
        quadro = ttk.LabelFrame(pai, text=titulo, padding=6)
        quadro.grid(row=0, column=coluna, sticky="ew", padx=3)
        rotulo = ttk.Label(quadro, text="-", font=("Segoe UI", 10, "bold"), wraplength=170, justify="left")
        rotulo.pack(anchor="w")
        return rotulo

    # ---- lógica de tela -----------------------------------------------------------
    def _ler_entrada(self) -> Entrada | None:
        try:
            return Entrada(
                grupo=next(g for g in GrupoMuscular if g.rotulo == self.v_grupo.get()),
                nivel=next(n for n in Nivel if n.rotulo == self.v_nivel.get()),
                series=int(self.v_series.get()),
                rir=self.RIRS[self.v_rir.get()],
                fadiga=float(self.v_fadiga.get()),
                horas=float(self.v_horas.get()),
                recuperacao=next(r for r in Recuperacao if r.rotulo == self.v_rec.get()),
            )
        except (ValueError, tk.TclError, StopIteration, KeyError):
            return None  # campo incompleto/ inválido: mantém o resultado anterior

    def _recalcular(self) -> None:
        entrada = self._ler_entrada()
        if entrada is None:
            return
        r = self.calc.calcular(entrada)
        self.resultado = r
        self.grafico.desenhar(r)
        self.canvas.draw_idle()

        agora = datetime.now()
        self.lbl_status.config(text=r.status)
        if r.horas_restantes > 0:
            self.lbl_ideal.config(
                text=f"em {fmt_horas(r.horas_restantes)}\n{fmt_data(agora + timedelta(hours=r.horas_restantes))}")
        else:
            self.lbl_ideal.config(text="agora")
        self.lbl_janela.config(text=f"{fmt_horas(r.janela_anabolica)} após o treino")
        self.lbl_freq.config(text=f"~{r.frequencia_semanal:.1f}x / semana")

        linhas = ["Recomendações"]
        linhas += [f"• {m}" for m in r.recomendacoes]
        linhas += ["", "Fatores aplicados (1.00 = neutro)"]
        linhas += [f"• {nome}: ×{valor:.2f}" for nome, valor in r.fatores.items()]
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(linhas))
        self.txt.config(state="disabled")

    def _salvar(self) -> None:
        entrada = self._ler_entrada()
        if entrada is None or self.resultado is None:
            messagebox.showwarning("Dados inválidos", "Revise os campos antes de salvar.")
            return
        self.repo.salvar(entrada, self.resultado)
        if self.ao_salvar:
            self.ao_salvar()
        messagebox.showinfo("Salvo", f"{entrada.grupo.rotulo} registrado no painel.")

    def _exportar(self) -> None:
        caminho = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")],
                                               initialfile="recuperacao_muscular.png")
        if caminho:
            self.grafico.salvar_png(caminho)


class TelaPainel(ttk.Frame):
    """Visão geral: status de cada grupo muscular já registrado."""

    def __init__(self, master: tk.Misc, repositorio: RepositorioCheckins) -> None:
        super().__init__(master, padding=8)
        self.repo = repositorio
        colunas = ("grupo", "medido", "fadiga", "status", "pronto")
        self.tabela = ttk.Treeview(self, columns=colunas, show="headings", height=14)
        for col, titulo, larg in (("grupo", "Grupo muscular", 170), ("medido", "Última medição", 140),
                                  ("fadiga", "Fadiga (0–10)", 100), ("status", "Status", 170),
                                  ("pronto", "Ideal para treinar em", 170)):
            self.tabela.heading(col, text=titulo)
            self.tabela.column(col, width=larg, anchor="w")
        self.tabela.tag_configure("pronto", background="#dff3e6")
        self.tabela.tag_configure("espera", background="#fdf0dc")
        self.tabela.pack(fill="both", expand=True)

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(8, 0))
        ttk.Button(barra, text="Atualizar", command=self.atualizar).pack(side="left")
        ttk.Button(barra, text="Limpar histórico", command=self._limpar).pack(side="left", padx=6)
        ttk.Label(barra, text="Mostra a última medição salva de cada grupo, comparada com o horário atual.",
                  foreground="#666").pack(side="left", padx=10)
        self.atualizar()

    def atualizar(self) -> None:
        self.tabela.delete(*self.tabela.get_children())
        agora = datetime.now()
        for linha in self.repo.ultimos_por_grupo():
            ideal = datetime.fromisoformat(linha["ideal_em"])
            falta = (ideal - agora).total_seconds() / 3600
            pronto = falta <= 0
            status = "Pronto" if pronto else f"Faltam {fmt_horas(falta)}"
            self.tabela.insert("", "end", tags=("pronto" if pronto else "espera",), values=(
                GrupoMuscular[linha["grupo"]].rotulo,
                fmt_data(datetime.fromisoformat(linha["registrado_em"])),
                f"{linha['fadiga']:.0f}", status, fmt_data(ideal)))

    def _limpar(self) -> None:
        if messagebox.askyesno("Limpar histórico", "Apagar todas as medições salvas?"):
            self.repo.limpar()
            self.atualizar()


class App(tk.Tk):
    """Janela principal."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Recovery Indicator – janela de recuperação para hipertrofia")
        self.geometry("1180x760")
        self.minsize(980, 640)
        try:
            ttk.Style(self).theme_use("clam")
        except tk.TclError:
            pass

        repo = RepositorioCheckins()
        calc = CalculadoraRecuperacao()
        abas = ttk.Notebook(self)
        abas.pack(fill="both", expand=True)

        self.painel = TelaPainel(abas, repo)
        self.calculadora = TelaCalculadora(abas, calc, repo, ao_salvar=self.painel.atualizar)
        abas.add(self.calculadora, text="Calculadora")
        abas.add(self.painel, text="Painel de grupos")


def executar() -> None:
    App().mainloop()
