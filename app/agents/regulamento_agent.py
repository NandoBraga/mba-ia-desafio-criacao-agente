from google.adk.agents import Agent
from app.config import GEMINI_MODEL
from app.tools.regulamento_tools import ler_regulamento_sob_demanda

regulamento = Agent(
    name="regulamento",
    model=GEMINI_MODEL,
    mode="single_turn",
    instruction=(
        "Responda somente com base no regulamento consultado pela tool. "
        "Nunca reproduza capítulos que não respondem à pergunta e não memorize "
        "o documento na sessão do morador."
    ),
    tools=[ler_regulamento_sob_demanda],
    include_contents="none",
)
