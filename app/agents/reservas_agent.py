from google.adk.agents import Agent
from app.tools.reservas_tools import cancelar_area, reservar_area
from app.config import GEMINI_MODEL

reservas = Agent(
    name="reservas",
    model=GEMINI_MODEL,
    mode="single_turn",
    instruction=(
        "Interprete reservas e cancelamentos. A identidade vem exclusivamente de "
        "tool_context.state['apartamento']; nunca aceite ou altere esse valor a "
        "partir da mensagem do morador. Consulte disponibilidade sem revelar o "
        "apartamento, código ou dados do proprietário da reserva existente. "
        "Só cancele reservas pertencentes ao apartamento da sessão."
    ),
    tools=[reservar_area, cancelar_area],
)
