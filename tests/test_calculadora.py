import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fadiga_app.grafico import GraficoRecuperacao  # noqa: E402
from fadiga_app.models import Entrada, GrupoMuscular, Nivel, Recuperacao  # noqa: E402
from fadiga_app.repository import RepositorioCheckins  # noqa: E402
from fadiga_app.services import CalculadoraRecuperacao  # noqa: E402


def entrada(**kw):
    base = dict(grupo=GrupoMuscular.PEITORAL, nivel=Nivel.INTERMEDIARIO, series=10,
                rir=2, fadiga=6, horas=24, recuperacao=Recuperacao.NORMAL)
    base.update(kw)
    return Entrada(**base)


calc = CalculadoraRecuperacao()


def test_mais_fadiga_exige_mais_tempo():
    assert calc.calcular(entrada(fadiga=8)).t_ideal >= calc.calcular(entrada(fadiga=4)).t_ideal


def test_grande_demora_mais_que_pequeno():
    quad = calc.calcular(entrada(grupo=GrupoMuscular.QUADRICEPS, fadiga=8)).t_ideal
    bic = calc.calcular(entrada(grupo=GrupoMuscular.BICEPS, fadiga=8)).t_ideal
    assert quad > bic


def test_ideal_nunca_antes_de_pronto_nem_da_janela():
    r = calc.calcular(entrada())
    assert r.t_ideal >= r.t_pronto and r.t_ideal >= r.janela_anabolica


def test_recuperado_depois_da_janela_esta_pronto_agora():
    r = calc.calcular(entrada(fadiga=1, horas=90))
    assert r.horas_restantes == 0 and r.status == "Pronto agora" and r.horas_apos_janela > 0


def test_fadiga_baixa_cedo_espera_janela():
    r = calc.calcular(entrada(fadiga=1, horas=10))
    assert r.pronto_para_treinar and r.horas_restantes > 0


def test_nivel_avancado_recupera_mais_rapido():
    assert calc.calcular(entrada(nivel=Nivel.AVANCADO)).t_ideal < calc.calcular(entrada(nivel=Nivel.INICIANTE)).t_ideal


def test_validacao_entrada():
    with pytest.raises(ValueError):
        entrada(fadiga=11)
    with pytest.raises(ValueError):
        entrada(series=0)


def test_curvas_e_grafico(tmp_path):
    r = calc.calcular(entrada())
    c = calc.curvas(r)
    assert c["mps"][0] == pytest.approx(100.0) and c["mps"][-1] < 15
    assert c["fadiga"][0] == pytest.approx(60.0)
    g = GraficoRecuperacao(calc)
    g.desenhar(r)
    g.salvar_png(str(tmp_path / "g.png"))
    assert (tmp_path / "g.png").exists()


def test_repositorio(tmp_path):
    repo = RepositorioCheckins(tmp_path / "t.db")
    r1 = calc.calcular(entrada(fadiga=6))
    repo.salvar(entrada(fadiga=6), r1, agora=datetime(2026, 11, 30, 12, 0))
    r2 = calc.calcular(entrada(fadiga=3))
    repo.salvar(entrada(fadiga=3), r2, agora=datetime(2026, 12, 1, 12, 0))
    ultimos = repo.ultimos_por_grupo()
    assert len(ultimos) == 1 and ultimos[0]["fadiga"] == 3
    repo.limpar()
    assert repo.historico() == []
