from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGULAMENTO = ROOT / "dados" / "regulamento.md"


def listar_capitulos_regulamento() -> dict:
    linhas = REGULAMENTO.read_text(encoding="utf-8").splitlines()
    return {"capitulos": [linha for linha in linhas if linha.startswith("#")], "total": len(linhas)}


def ler_regulamento_sob_demanda(pergunta: str) -> str:
    """Consulta pontual de um único trecho, sem carregar o documento inteiro."""
    linhas = REGULAMENTO.read_text(encoding="utf-8").splitlines()
    termos = [termo.lower() for termo in pergunta.split() if len(termo) > 3]
    cabecalhos = [i for i, linha in enumerate(linhas) if linha.startswith("#")]
    melhor = None
    melhor_pontos = 0
    for pos, inicio in enumerate(cabecalhos):
        fim = cabecalhos[pos + 1] if pos + 1 < len(cabecalhos) else len(linhas)
        trecho = "\n".join(linhas[inicio:fim])
        pontos = sum(termo in trecho.lower() for termo in termos)
        if pontos > melhor_pontos:
            melhor, melhor_pontos = trecho, pontos
    return melhor[:4000] if melhor else "Não encontrei um capítulo pertinente à pergunta."
