"""Niveau 2 : agent avec outils (boucle LLM -> outil -> LLM -> ... -> réponse).

Par rapport au N1, on ajoute des OUTILS que le LLM peut appeler lui-même :
recherche dans les documents (le RAG du N1), infos des films, calcul exact des durées,
programme de visionnage, et sauvegarde d'une watchlist (avec confirmation obligatoire).
Même LLM (llm.py) et même prompt système de base (n0.py).
"""
import json
import re
import time

from rag_marvel_companion.llm import MODEL, client
from rag_marvel_companion.n0 import SYSTEM_PROMPT
from rag_marvel_companion.outils import DESCRIPTIONS, executer_outil

NB_ETAPES_MAX = 6          # au-delà, on arrête l'agent (évite les boucles infinies)

CONSIGNES_AGENT = """
Tu disposes d'outils. Règles :
- Pour une question sur l'histoire, un personnage ou un événement : utilise rechercher_documents
  (requête en anglais), puis réponds UNIQUEMENT avec les passages et cite-les avec [n].
- Pour une durée, une date de sortie ou un calcul : utilise chercher_film ou calculer_duree_totale.
  Ne calcule jamais toi-même.
- Pour un programme de visionnage : utilise programme_visionnage, puis présente le programme
  dans l'ordre avec la durée totale.
- Sauvegarder une watchlist est IRRÉVERSIBLE : demande toujours la confirmation de l'utilisateur
  avant ; ne mets confirme_par_utilisateur=true que s'il a explicitement dit oui.
- Si les outils ne donnent pas l'information, réponds « Je ne sais pas » sans inventer.
- Si la question est ambiguë, demande une précision au lieu d'appeler des outils.
- Réponds en français.
"""


def message_assistant(message):
    """Transforme la réponse du LLM en message à remettre dans l'historique."""
    sortie = {"role": "assistant", "content": message.content or ""}
    if message.tool_calls:
        sortie["tool_calls"] = [
            {"id": appel.id, "type": "function",
             "function": {"name": appel.function.name, "arguments": appel.function.arguments}}
            for appel in message.tool_calls
        ]
    return sortie


def n2(question):
    """Niveau 2 : agent. Même format de sortie que n1(), plus la trace des outils appelés."""
    debut = time.perf_counter()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + CONSIGNES_AGENT},
        {"role": "user", "content": question},
    ]
    tokens = 0
    passages_vus = []          # tous les passages retrouvés, numérotés 1..n
    trace = []                 # les outils appelés, dans l'ordre
    reponse, finish_reason = "", "max_etapes"

    for etape in range(NB_ETAPES_MAX):
        resultat = client.chat.completions.create(
            model=MODEL, messages=messages, tools=DESCRIPTIONS, tool_choice="auto",
            temperature=0, reasoning_effort="low", max_completion_tokens=2048,
        )
        tokens += resultat.usage.total_tokens
        message = resultat.choices[0].message
        messages.append(message_assistant(message))

        if not message.tool_calls:                 # plus d'outil demandé -> réponse finale
            reponse = message.content or ""
            finish_reason = resultat.choices[0].finish_reason
            break

        for appel in message.tool_calls:           # le LLM a demandé un ou plusieurs outils
            try:
                arguments = json.loads(appel.function.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}
            sortie_outil = executer_outil(appel.function.name, arguments, passages_vus)
            trace.append({"outil": appel.function.name, "arguments": arguments})
            messages.append({"role": "tool", "tool_call_id": appel.id,
                             "content": json.dumps(sortie_outil, ensure_ascii=False)})

    if not reponse:
        reponse = "Je ne sais pas."               # l'agent n'a pas conclu dans le nombre d'étapes

    numeros = sorted({int(n) for n in re.findall(r"\[(\d+)\]", reponse)})
    citations = [
        {"numero": n, "titre": passages_vus[n - 1]["titre"], "section": passages_vus[n - 1]["section"],
         "url": passages_vus[n - 1]["url"]}
        for n in numeros if 1 <= n <= len(passages_vus)
    ] + [{"numero": n, "invalide": True} for n in numeros if not 1 <= n <= len(passages_vus)]

    return {
        "reponse": reponse,
        "tokens": tokens,
        "latence": round(time.perf_counter() - debut, 3),
        "finish_reason": finish_reason,
        "passages": [{"rang": i, "id": p["id"], "titre": p["titre"], "section": p["section"]}
                     for i, p in enumerate(passages_vus, start=1)],
        "citations": citations,
        "outils": trace,
    }


if __name__ == "__main__":
    for question in [
        "J'ai vu Avengers: Endgame et je dispose de 10 heures. Prépare-moi un programme avant Avengers: Doomsday.",
        "Quels sont les liens entre les Fantastic Four et Doctor Doom ?",
        "Sauvegarde ce programme dans ma watchlist.",
    ]:
        r = n2(question)
        print(f"\nQ : {question}")
        print(f"Outils : {[t['outil'] for t in r['outils']]}")
        print(f"R : {r['reponse']}")
        print(f"Tokens : {r['tokens']}, latence : {r['latence']} s, fin : {r['finish_reason']}")
