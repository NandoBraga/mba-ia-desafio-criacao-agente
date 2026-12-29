"""Testes offline do Aurora: não inicia a API nem chama um LLM externo."""
from __future__ import annotations

import concurrent.futures
import inspect
import sqlite3
from pathlib import Path

import pytest

from app import db
from app.agents import principal, reservas, visitantes, regulamento_tool
from app.tools.reservas_tools import _obter_apartamento_sessao as obter_reserva_apt
from app.tools.visitantes_tools import _obter_apartamento_sessao as obter_visitante_apt


@pytest.fixture()
def banco_isolado(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "aurora.db")
    db.init_db(reset=True)
    yield


def test_topologia_adk_sem_tools_de_dominio_no_principal():
    assert principal.mode == "chat"
    assert {agent.name for agent in principal.sub_agents} == {"reservas", "visitantes"}
    assert all(agent.mode == "single_turn" for agent in principal.sub_agents)
    assert any(type(tool).__name__ == "AgentTool" for tool in principal.tools)


def test_tools_de_identidade_nao_recebem_apartamento():
    for agent in (reservas, visitantes):
        for tool in agent.tools:
            if callable(tool):
                assert "apartamento" not in inspect.signature(tool).parameters


def test_agente_reservas_aplica_garantia_2():
    assert "tool_context.state['apartamento']" in reservas.instruction
    assert "mensagem do morador" in reservas.instruction


def test_agente_visitantes_aplica_garantia_2():
    assert "tool_context.state['apartamento']" in visitantes.instruction
    assert "visitantes de terceiros" in visitantes.instruction


def test_tools_obtem_apartamento_por_funcao_de_sessao():
    class Context:
        state = {"apartamento": " 101 "}

    context = Context()
    assert obter_reserva_apt(context) == "101"
    assert obter_visitante_apt(context) == "101"


def test_isolamento_e_reserva_inicial(banco_isolado):
    connection = db.connect()
    assert connection.execute(
        "SELECT 1 FROM reservations WHERE apartamento=? AND codigo=?", ("302", "RSV-4821")
    ).fetchone()
    assert not connection.execute(
        "SELECT 1 FROM reservations WHERE apartamento=? AND codigo=?", ("101", "RSV-4821")
    ).fetchone()
    connection.close()


def test_codigo_cancelado_nao_e_reutilizado(banco_isolado):
    connection = db.connect()
    connection.execute("UPDATE reservations SET ativo=0 WHERE codigo='RSV-1377'")
    code = db.new_code(connection)
    assert code != "RSV-1377"
    connection.close()


def test_exclusividade_atomica_na_gravacao(banco_isolado):
    def reservar(apt):
        connection = db.connect()
        try:
            code = db.new_code(connection)
            connection.execute(
                "INSERT INTO reservations VALUES (?,?,?,?,1)",
                (code, apt, "salao-de-festas", "2030-05-11"),
            )
            connection.commit()
            return True
        except sqlite3.IntegrityError:
            connection.rollback()
            return False
        finally:
            connection.close()

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(reservar, ("101", "102", "201", "202")))
    assert sum(results) == 1


def test_regulamento_exposto_como_agent_tool_sem_historico_na_sessao():
    assert type(regulamento_tool).__name__ == "AgentTool"
    assert "regulamento" not in principal.instruction.lower()

