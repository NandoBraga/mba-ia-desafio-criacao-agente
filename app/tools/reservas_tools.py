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

def listar_areas_comuns() -> dict[str, Any]:
    """Lista todas as áreas comuns do Residencial Aurora com id, nome e taxa em reais."""
    return {"areas": db.listar_areas()}

@dataclass(frozen=True)
class ReservaIntent:
    operacao: str
    area: str | None
    data: str | None


def parse_reserva(texto: str) -> ReservaIntent:
    """Extrai intenção, área e data sem aceitar apartamento da mensagem."""
    lower = texto.lower()
    area = None
    if "salão" in lower or "salao" in lower:
        area = "salao-de-festas"
    elif "churrasqueira" in lower:
        area = "churrasqueira"
    elif "quadra" in lower:
        area = "quadra"
    data = re.search(r"\b\d{4}-\d{2}-\d{2}\b", texto)
    operacao = "cancelar" if "cancel" in lower or "cancele" in lower else "reservar"
    return ReservaIntent(operacao, area, data.group(0) if data else None)


def reservar_area(area: str, data: str, tool_context: ToolContext) -> dict:
    """Reserva atomicamente; áreas tarifadas pausam no ADK antes de gravar."""
    apartamento = _obter_apartamento_sessao(tool_context)
    taxa = {"salao-de-festas": 150.0, "churrasqueira": 80.0, "quadra": 0.0}.get(area)
    if taxa is None:
        return {"status": "erro", "mensagem": "Área inválida."}
    if taxa > 0 and not tool_context.tool_confirmation:
        tool_context.request_confirmation(
            hint="Confirme a cobrança da reserva.",
            payload={"acao": "reservar", "area": area, "data": data, "taxa": taxa},
        )
        return {"status": "confirmacao_pendente", "area": area, "data": data, "taxa": taxa}
    connection = db.connect()
    try:
        code, motivo = db.create_reservation_atomic(connection, apartamento, area, data)
        if not code:
            return {"status": "recusada", "motivo": motivo}
        return {"status": "criada", "codigo": code, "area": area, "data": data}
    except Exception as exc:
        raise
    finally:
        connection.close()


def cancelar_area(area: str, data: str, tool_context: ToolContext) -> dict:
    apartamento = _obter_apartamento_sessao(tool_context)
    connection = db.connect()
    count = db.cancel_reservation(connection, apartamento, area, data)
    connection.close()
    return {"status": "cancelada" if count else "nao_encontrada", "area": area, "data": data}


def listar_reservas(tool_context: ToolContext) -> list[dict]:
    connection = db.connect()
    rows = db.list_reservations(connection, _obter_apartamento_sessao(tool_context))
    connection.close()
    return [dict(row) for row in rows]
