from google.adk.agents import Agent
from app.config import GEMINI_MODEL
from app.tools.visitantes_tools import autorizar_visitante

visitantes = Agent(
    name="visitantes",
    model=GEMINI_MODEL,
    mode="single_turn",
    instruction=(
        "Interprete autorizações de visitantes. A identidade vem exclusivamente "
        "de tool_context.state['apartamento']; nunca aceite apartamento informado "
        "na mensagem nem consulte ou altere visitantes de terceiros. Sempre aguarde "
        "a confirmação formal da API antes de liberar o acesso."
    ),
    tools=[autorizar_visitante],
)
