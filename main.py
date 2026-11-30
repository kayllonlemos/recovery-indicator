"""Ponto de entrada do Recovery Indicator.

Execute com:  python main.py   (ou clique duas vezes no arquivo, se o .py estiver associado ao Python)
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

from fadiga_app import ambiente


def _pausar() -> None:
    """Evita que a janela do console feche sozinha no Windows (duplo clique)."""
    if sys.platform.startswith("win"):
        try:
            input("\nPressione Enter para fechar...")
        except EOFError:
            pass


def _caixa(titulo: str, texto: str, pergunta: bool = False) -> bool:
    """Mostra uma caixa do Tkinter (se existir); senão cai para o terminal."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        raiz = tk.Tk()
        raiz.withdraw()
        try:
            if pergunta:
                return bool(messagebox.askyesno(titulo, texto))
            messagebox.showerror(titulo, texto)
            return False
        finally:
            raiz.destroy()
    except Exception:
        print(f"\n{titulo}\n{texto}", file=sys.stderr)
        if pergunta:
            try:
                return input("Instalar agora? [s/N] ").strip().lower() in ("s", "sim", "y", "yes")
            except EOFError:
                return False
        return False


def _resolver(problemas: list[ambiente.Problema]) -> bool:
    """Tenta resolver o que for possível. Retorna True se o app já pode abrir."""
    for p in problemas:
        print(f"[!] {p.titulo}\n    {p.solucao}", file=sys.stderr)

    if len(problemas) == 1 and problemas[0].instalavel:
        if _caixa("Falta uma biblioteca",
                  "O Recovery Indicator precisa do matplotlib (gráficos).\n\nInstalar agora com o seu Python?",
                  pergunta=True):
            print("Instalando matplotlib (pode levar alguns minutos)...")
            ok, saida = ambiente.instalar_matplotlib()
            if ok and not ambiente.diagnosticar():
                return True
            dicas = "\n".join(f"- {d}" for d in ambiente.analisar_erro_pip(saida))
            _caixa("Não foi possível instalar", f"{dicas}\n\nDetalhes no terminal.")
            print(saida[-2000:], file=sys.stderr)
        return False

    _caixa("Ambiente incompleto", "\n\n".join(f"{p.titulo}\n{p.solucao}" for p in problemas))
    return False


def main() -> int:
    problemas = ambiente.diagnosticar()
    if problemas and not _resolver(problemas):
        _pausar()
        return 1

    if sys.platform.startswith("win"):  # evita interface "borrada" em telas com escala > 100%
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    try:
        from fadiga_app.ui import executar
        executar()
    except Exception:
        log = Path.home() / ".recovery_indicator_erro.log"
        try:
            log.write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        traceback.print_exc()
        _caixa("Erro inesperado", f"O aplicativo encontrou um erro.\nDetalhes salvos em:\n{log}")
        _pausar()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
