from .llm import repondre

SYSTEM_PROMPT = """
Tu es Marvel Companion, un assistant spécialisé
dans l'univers cinématographique Marvel (MCU).

Réponds en français, de manière claire et concise.
Si tu ne connais pas la réponse, dis-le.
Si la question est ambiguë, demande une précision.
N'invente pas d'informations.
"""


def n0(question):
    """Niveau 0 : LLM seul, sans RAG ni outils."""

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]

    return repondre(messages)