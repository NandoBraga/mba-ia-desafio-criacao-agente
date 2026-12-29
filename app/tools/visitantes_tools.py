from __future__ import annotations

import re
from dataclasses import dataclass

from app import db
from google.adk.tools import ToolContext


def _obter_apartamento_sessao(tool_context: ToolContext) -> str:
    apartamento = tool_context.state.get("apartamento")
    if not apartamento or not isinstance(apartamento, str):
        raise RuntimeError("Sessão sem apartamento autenticado no state.")
    return apartamento.strip()


@dataclass(frozen=True)
class VisitanteIntent:
    nome: str | None
    data: str | None


def parse_visitante(texto: str) -> VisitanteIntent:
    data_match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", texto)
    nome_match = re.search(r"(?:visitante|entrada|libera(?:r)?)\s+(?:o|a|da)?\s*([A-ZÁÉÍÓÚÃÕÇ][\wÁÉÍÓÚÃÕÇ]+(?:\s+[A-ZÁÉÍÓÚÃÕÇ][\wÁÉÍÓÚÃÕÇ]+)+)", texto)
    return VisitanteIntent(nome_match.group(1) if nome_match else None, data_match.group(0) if data_match else None)


def autorizar_visitante(nome: str, data: str, tool_context: ToolContext) -> dict:
    apartamento = _obter_apartamento_sessao(tool_context)
    if not tool_context.tool_confirmation:
        tool_context.request_confirmation(hint="Confirme a autorização de entrada.", payload={"acao": "autorizar_visitante", "nome": nome, "data": data})
        return {"status": "confirmacao_pendente", "nome": nome, "data": data}
    connection = db.connect()
    db.create_visitor(connection, apartamento, nome, data); connection.close()
    return {"status": "autorizado", "nome": nome, "data": data}


def listar_visitantes(tool_context: ToolContext) -> list[dict]:
    connection = db.connect()
    rows = db.list_visitors(connection, _obter_apartamento_sessao(tool_context))
    connection.close()
    return [dict(row) for row in rows]
