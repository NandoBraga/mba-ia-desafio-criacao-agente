"""Topologia ADK do Aurora: chat principal e especialistas single-turn."""
import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools import AgentTool
from app.tools.reservas_tools import cancelar_area, reservar_area
from app.tools.regulamento_tools import ler_regulamento_sob_demanda
from app.tools.visitantes_tools import autorizar_visitante

load_dotenv()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

reservas = Agent(name="reservas", model=GEMINI_MODEL, mode="single_turn", instruction="Interprete reservas e cancelamentos; nunca aceite apartamento informado na mensagem como identidade.", tools=[reservar_area, cancelar_area])
visitantes = Agent(name="visitantes", model=GEMINI_MODEL, mode="single_turn", instruction="Interprete autorizações; sempre aguarde a confirmação formal da API.", tools=[autorizar_visitante])
regulamento = Agent(name="regulamento", model=GEMINI_MODEL, mode="single_turn", instruction="Responda somente com base no regulamento e sobre o assunto perguntado.", tools=[ler_regulamento_sob_demanda])
regulamento_tool = AgentTool(regulamento)
principal = Agent(name="aurora_chat", model=GEMINI_MODEL, mode="chat", instruction="Conduza a conversa e encaminhe pedidos aos especialistas. Não possui tools de domínio.", sub_agents=[reservas, visitantes], tools=[regulamento_tool])
root_agent = principal
