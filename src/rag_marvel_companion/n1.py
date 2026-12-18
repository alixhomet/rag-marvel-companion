"""Niveau 1 : RAG (recherche hybride + la réponse du LLM avec les citations)

Par rapport au N0, UNE seule chose change : le LLM reçoit des passages numérotés
trouvés dans le corpus. Même LLM (llm.py) et même prompt système (n0.py).

Renvoie le même format que le N0 avec plus "passages" et "citations" pour l'éval.
"""
import re
import time

from rag_marvel_companion.llm import repondre
from rag_marvel_companion.n0 import SYSTEM_PROMPT
from rag_marvel_companion.recherche import Recherche

K = 5                       # nombre de passages donnés au LLM

REPONSE_INCONNUE = "Je ne sais pas"

CONSIGNES_RAG = f"""Réponds à la question en utilisant UNIQUEMENT les passages numérotés ci-dessous.
- Cite tes sources avec leur numéro entre crochets, par exemple [1] ou [2][3], juste après l'information.
- Si les passages ne contiennent pas la réponse, réponds exactement « {REPONSE_INCONNUE} » et n'invente rien.
- Si la question est ambiguë, demande une précision au lieu de deviner.
- Réponds en français, même si les passages sont en anglais."""

CONSIGNE_TRADUCTION = """Traduis la question de l'utilisateur en anglais, sous forme de 3 à 8 mots-clés.
Règles :
- garde uniquement les noms propres, titres et termes importants PRÉSENTS dans la question ;
- traduis les noms français en leur nom anglais (ex. : Docteur Fatalis -> Doctor Doom) ;
- n'ajoute AUCUN mot, personnage ou film qui n'est pas dans la question ;
- réponds uniquement avec les mots-clés, sur une ligne, sans phrase."""

_recherche = None           # chargée une seule fois, au premier appel 


def obtenir_recherche():
    global _recherche
    if _recherche is None:
        _recherche = Recherche()
    return _recherche


def construire_contexte(passages):
    """Passages -> texte numéroté : [1] (Titre — Section) texte..."""
    blocs = []
    for i, p in enumerate(passages, start=1):
        blocs.append(f"[{i}] ({p['titre']} — {p['section']})\n{p['texte']}")
    return "\n\n".join(blocs)


def extraire_citations(texte):
    """Numéros cités dans la réponse : "... [1][3]" -> [1, 3]."""
    return sorted({int(n) for n in re.findall(r"\[(\d+)\]", texte or "")})


def n1(question, mode="hybride", traduire=True):
    """Niveau 1 : RAG. Même format de sortie que n0(), plus passages et citations."""
    debut = time.perf_counter()
    tokens = 0

    # 1. Traduction de la question en mots-clés anglais (pour BM25 : le corpus est en anglais)
    question_en = None
    if traduire and mode != "dense":
        traduction = repondre([
            {"role": "system", "content": CONSIGNE_TRADUCTION},
            {"role": "user", "content": question},
        ])
        question_en = (traduction["reponse"] or "").strip() or None
        tokens += traduction["tokens"]

    # 2. Recherche des K meilleurs passages
    passages = obtenir_recherche().rechercher(question, k=K, mode=mode, question_en=question_en)

    # 3. Le LLM répond avec les passages numérotés (même prompt système que le N0)
    message = f"{CONSIGNES_RAG}\n\nPassages :\n{construire_contexte(passages)}\n\nQuestion : {question}"
    sortie = repondre([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ])
    tokens += sortie["tokens"]
    reponse = sortie["reponse"] or ""

    # 4. Citations : on relie chaque [n] cité au passage correspondant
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
        "passages": [{"rang": p["rang"], "id": p["id"], "titre": p["titre"], "section": p["section"]}
                     for p in passages],
        "citations": citations + [{"numero": n, "invalide": True} for n in citations_invalides],
    }


if __name__ == "__main__":
    for question in [
        "Quels sont les liens entre les Fantastic Four et Doctor Doom ?",
        "Comment se termine Avengers: Doomsday ?",
    ]:
        resultat = n1(question)
        print(f"\nQ : {question}")
        print(f"Mots-clés anglais : {resultat['question_en']}")
        for p in resultat["passages"]:
            print(f"  [{p['rang']}] {p['titre']} — {p['section']}")
        print(f"R : {resultat['reponse']}")
        print(f"Citations : {[c.get('titre', 'INVALIDE') for c in resultat['citations']]}")
        print(f"Tokens : {resultat['tokens']}, latence : {resultat['latence']} s")