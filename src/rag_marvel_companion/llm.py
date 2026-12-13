import os
import time

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL = "openai/gpt-oss-20b"

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def repondre(messages):
    """Interroge le LLM et récupère les métriques."""

    debut = time.perf_counter()

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0,
        reasoning_effort="low",
        max_completion_tokens=2048
    )

    latence = time.perf_counter() - debut

    return {
        "reponse": response.choices[0].message.content,
        "tokens": response.usage.total_tokens,
        "latence": round(latence, 3),
        "finish_reason": response.choices[0].finish_reason
    }