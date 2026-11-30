"""Persistência local em SQLite (histórico de medições por grupo muscular)."""
from __future__ import annotations

import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from .models import Entrada, Resultado


def caminho_padrao() -> Path:
    """Pasta do usuário; se não houver permissão de escrita, usa a pasta temporária."""
    for base in (Path.home(), Path(tempfile.gettempdir())):
        pasta = base / ".recovery_indicator"
        try:
            pasta.mkdir(parents=True, exist_ok=True)
            return pasta / "checkins.db"
        except OSError:
            continue
    return Path("checkins.db")


class RepositorioCheckins:
    """CRUD mínimo sobre a tabela ``checkins``."""

    def __init__(self, caminho: str | Path | None = None) -> None:
        self.caminho = str(caminho or caminho_padrao())
        self._criar_tabela()

    def _conectar(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.caminho)
        con.row_factory = sqlite3.Row
        return con

    def _criar_tabela(self) -> None:
        con = self._conectar()
        try:
            with con:
                con.execute(
                    """CREATE TABLE IF NOT EXISTS checkins (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        grupo TEXT NOT NULL,
                        nivel TEXT NOT NULL,
                        series INTEGER NOT NULL,
                        rir INTEGER NOT NULL,
                        fadiga REAL NOT NULL,
                        horas REAL NOT NULL,
                        recuperacao TEXT NOT NULL,
                        registrado_em TEXT NOT NULL,
                        pronto_em TEXT NOT NULL,
                        ideal_em TEXT NOT NULL
                    )"""
                )
        finally:
            con.close()

    def salvar(self, e: Entrada, r: Resultado, agora: datetime | None = None) -> int:
        agora = agora or datetime.now()
        treino_em = agora - timedelta(hours=e.horas)
        con = self._conectar()
        try:
            with con:
                cur = con.execute(
                    """INSERT INTO checkins (grupo, nivel, series, rir, fadiga, horas, recuperacao,
                           registrado_em, pronto_em, ideal_em)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (
                        e.grupo.name, e.nivel.name, e.series, e.rir, e.fadiga, e.horas,
                        e.recuperacao.name, agora.isoformat(timespec="seconds"),
                        (treino_em + timedelta(hours=r.t_pronto)).isoformat(timespec="seconds"),
                        (treino_em + timedelta(hours=r.t_ideal)).isoformat(timespec="seconds"),
                    ),
                )
                return int(cur.lastrowid)
        finally:
            con.close()

    def _consultar(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        con = self._conectar()
        try:
            return con.execute(sql, params).fetchall()
        finally:
            con.close()

    def ultimos_por_grupo(self) -> list[sqlite3.Row]:
        return self._consultar(
            """SELECT c.* FROM checkins c
               JOIN (SELECT grupo, MAX(id) AS mid FROM checkins GROUP BY grupo) m
                 ON c.id = m.mid
               ORDER BY c.ideal_em"""
        )

    def historico(self, limite: int = 100) -> list[sqlite3.Row]:
        return self._consultar("SELECT * FROM checkins ORDER BY id DESC LIMIT ?", (limite,))

    def limpar(self) -> None:
        con = self._conectar()
        try:
            with con:
                con.execute("DELETE FROM checkins")
        finally:
            con.close()
