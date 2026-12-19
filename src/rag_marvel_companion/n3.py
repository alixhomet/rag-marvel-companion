"""Niveau 3 : RAG du N1 + reranking par cross-encoder.

Par rapport au N1, UNE seule chose change (ablation propre) : au lieu de donner au LLM
les 5 premiers chunks de l'hybride, on prend les 20 premiers, un cross-encoder les
rescore, et on donne au LLM les 5 meilleurs après reranking.
Même traduction, même prompt, même LLM, même format de sortie que n1().
"""
import time

from rag_marvel_companion.llm import repondre
from rag_marvel_companion.n0 import SYSTEM_PROMPT
from rag_marvel_companion.n1 import (CONSIGNE_TRADUCTION, CONSIGNES_RAG, K, construire_contexte,
                                     extraire_citations, obtenir_recherche)
from rag_marvel_companion.reranker import NB_CANDIDATS, Reranker

_reranker = None


def obtenir_reranker():
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker


def n3(question):
    debut = time.perf_counter()
    tokens = 0

    # 1. Traduction en mots-clés anglais (identique au N1)
    traduction = repondre([
        {"role": "system", "content": CONSIGNE_TRADUCTION},
        {"role": "user", "content": question},
    ])
    question_en = (traduction["reponse"] or "").strip() or None
    tokens += traduction["tokens"]

    # 2. Hybride -> 20 candidats -> reranking -> 5 passages
    candidats = obtenir_recherche().rechercher(question, k=NB_CANDIDATS, mode="hybride",
                                               question_en=question_en)
    passages = obtenir_reranker().reordonner(question, candidats, k=K)

    # 3. Réponse du LLM (identique au N1)
    message = f"{CONSIGNES_RAG}\n\nPassages :\n{construire_contexte(passages)}\n\nQuestion : {question}"
    sortie = repondre([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ])
    tokens += sortie["tokens"]
    reponse = sortie["reponse"] or ""

    # 4. Citations (identique au N1)
    numeros = extraire_citations(reponse)
    citations = [
        {"numero": n, "titre": passages[n - 1]["titre"], "section": passages[n - 1]["section"],
         "url": passages[n - 1]["url"]}
        for n in numeros if 1 <= n <= len(passages)
    ]
    citations_invalides = [n for n in numeros if not 1 <= n <= len(passages)]

    return {
        "reponse": reponse,
        "tokens": tokens,
        "latence": round(time.perf_counter() - debut, 3),
        "finish_reason": sortie["finish_reason"],
        "question_en": question_en,
        "passages": [{"rang": p["rang"], "rang_hybride": p["rang_hybride"], "id": p["id"],
                      "titre": p["titre"], "section": p["section"]} for p in passages],
        "citations": citations + [{"numero": n, "invalide": True} for n in citations_invalides],
    }


if __name__ == "__main__":
    resultat = n3("Qui décapite Thanos lors de la première confrontation dans Avengers: Endgame (2019) ?")
    for p in resultat["passages"]:
        print(f"  [{p['rang']}] (hybride : {p['rang_hybride']}) {p['titre']} — {p['section']}")
    print("R :", resultat["reponse"])
