from google.adk.agents import Agent
from google.adk.tools import AgentTool
from app.config import GEMINI_MODEL
from .reservas_agent import reservas
from .visitantes_agent import visitantes
from .regulamento_agent import regulamento

regulamento_tool = AgentTool(regulamento)
principal = Agent(
    name="aurora_chat",
    model=GEMINI_MODEL,
    mode="chat",
    instruction="Conduza a conversa e encaminhe pedidos aos especialistas. Não possui tools de domínio.",
    sub_agents=[reservas, visitantes],
    tools=[regulamento_tool],
)
root_agent = principal
