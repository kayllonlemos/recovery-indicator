"""Diagnóstico do ambiente (Python, Tkinter, matplotlib) e ajuda para erros de instalação."""
from __future__ import annotations

import importlib
import subprocess
import sys
from dataclasses import dataclass

VERSAO_MINIMA = (3, 9)
PACOTE_PIP = "matplotlib"


@dataclass(frozen=True)
class Problema:
    codigo: str
    titulo: str
    solucao: str
    instalavel: bool = False  # True: o app pode tentar resolver com pip


def _importar(nome: str):
    return importlib.import_module(nome)


def _dica_tkinter() -> str:
    if sys.platform.startswith("win"):
        return ("Reinstale o Python em python.org, escolha 'Modify' e marque 'tcl/tk and IDLE' "
                "(ou rode o instalador de novo com essa opção).")
    if sys.platform == "darwin":
        return "No macOS: 'brew install python-tk' (ou use o instalador oficial de python.org)."
    return "No Linux (Debian/Ubuntu): 'sudo apt install python3-tk'. Fedora: 'sudo dnf install python3-tkinter'."


def diagnosticar() -> list[Problema]:
    """Retorna a lista de problemas que impedem o app de abrir (vazia = tudo certo)."""
    if sys.version_info < VERSAO_MINIMA:
        atual = ".".join(map(str, sys.version_info[:3]))
        return [Problema("python", f"Python {atual} é antigo demais",
                         "Instale o Python 3.10 ou superior (recomendado 3.11/3.12) em python.org.")]
    problemas: list[Problema] = []
    try:
        _importar("tkinter")
    except Exception:  # ImportError, ou falha ao carregar a biblioteca Tcl/Tk
        problemas.append(Problema("tkinter", "O Tkinter não está disponível neste Python", _dica_tkinter()))
    try:
        _importar("matplotlib")
        if not any(p.codigo == "tkinter" for p in problemas):
            _importar("matplotlib.backends.backend_tkagg")
    except Exception:
        problemas.append(Problema(
            "matplotlib", "A biblioteca matplotlib não está instalada",
            f'Rode: "{sys.executable}" -m pip install matplotlib', instalavel=True))
    return problemas


def instalar_matplotlib() -> tuple[bool, str]:
    """Instala com o MESMO Python que está executando o app (evita o erro de 'pip de outro Python')."""
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", PACOTE_PIP]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except Exception as exc:  # timeout, executável inexistente etc.
        return False, str(exc)
    saida = (r.stdout or "") + (r.stderr or "")
    if r.returncode == 0:
        importlib.invalidate_caches()
    return r.returncode == 0, saida


def analisar_erro_pip(saida: str) -> list[str]:
    """Converte a saída de erro do pip em dicas práticas (ordem: mais provável primeiro)."""
    s = saida.lower()
    py = f'"{sys.executable}"'
    dicas: list[str] = []
    if "no module named pip" in s:
        dicas.append(f"pip ausente: rode {py} -m ensurepip --upgrade e tente de novo.")
    if "externally-managed-environment" in s:
        dicas.append("Python gerenciado pelo sistema (Linux): crie um ambiente virtual com "
                     "'python3 -m venv .venv', ative-o e rode 'pip install -r requirements.txt'.")
    if "permission denied" in s or "winerror 5" in s or "access is denied" in s:
        dicas.append("Sem permissão para instalar: use um ambiente virtual (python -m venv .venv) "
                     "ou adicione --user ao comando pip.")
    if any(k in s for k in ("ssl", "certificate", "proxy", "connection", "timed out", "network")):
        dicas.append("Problema de rede/proxy/certificado: verifique a internet; em rede da faculdade/empresa "
                     "tente: pip install matplotlib --trusted-host pypi.org --trusted-host files.pythonhosted.org")
    if any(k in s for k in ("no matching distribution", "could not find a version", "requires-python")):
        dicas.append("Nenhuma versão compatível: atualize o pip (python -m pip install --upgrade pip) e use "
                     "Python 3.10–3.13 de 64 bits (Pythons muito novos/antigos ou 32 bits podem não ter pacote pronto).")
    if any(k in s for k in ("failed building wheel", "microsoft visual c++", "subprocess-exited-with-error")):
        dicas.append("Falha ao compilar: normalmente falta um pacote pré-compilado para o seu Python. "
                     "Troque para Python 3.11/3.12 (64 bits) em vez de instalar compiladores.")
    if not dicas:
        dicas.append("Erro não reconhecido: atualize o pip (python -m pip install --upgrade pip), "
                     "tente num ambiente virtual novo e leia a última linha da mensagem acima.")
    return dicas
