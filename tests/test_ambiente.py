import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fadiga_app import ambiente  # noqa: E402


def test_sem_problemas(monkeypatch):
    monkeypatch.setattr(ambiente, "_importar", lambda nome: object())
    assert ambiente.diagnosticar() == []


def test_matplotlib_ausente_e_instalavel(monkeypatch):
    def falso(nome):
        if nome.startswith("matplotlib"):
            raise ImportError(nome)
        return object()
    monkeypatch.setattr(ambiente, "_importar", falso)
    p = ambiente.diagnosticar()
    assert [x.codigo for x in p] == ["matplotlib"] and p[0].instalavel


def test_tkinter_ausente_nao_e_instalavel(monkeypatch):
    def falso(nome):
        if nome == "tkinter":
            raise ImportError(nome)
        return object()
    monkeypatch.setattr(ambiente, "_importar", falso)
    p = ambiente.diagnosticar()
    assert p[0].codigo == "tkinter" and not p[0].instalavel


def test_python_antigo(monkeypatch):
    monkeypatch.setattr(ambiente, "VERSAO_MINIMA", (99, 0))
    assert ambiente.diagnosticar()[0].codigo == "python"


def test_dicas_pip():
    assert "venv" in ambiente.analisar_erro_pip("error: externally-managed-environment")[0]
    assert "trusted-host" in ambiente.analisar_erro_pip("SSLError CERTIFICATE_VERIFY_FAILED")[0]
    assert "ensurepip" in ambiente.analisar_erro_pip("No module named pip")[0]
    assert ambiente.analisar_erro_pip("???")  # sempre devolve alguma orientação
