"""Fusion RRF (Reciprocal Rank Fusion),

Combine plusieurs classements (BM25 et dense) en ne regardant que les rangs.
Chaque chunk gagne 1 / (k + rang) points par classement puis on additionne.
"""
from collections import defaultdict

from rag_marvel_companion.bm25 import score_du_resultat


def fusion_rrf(classements, k=60):
    """classements : liste de classements, chacun = liste de numéros du meilleur au moins bon.
    Renvoie une liste de (numéro, score RRF), du meilleur au moins bon."""
    scores = defaultdict(float)                 # numéro -> total des points (0 au départ)

    for classement in classements:              # pour chaque juge (BM25, puis dense)
        for rang, numero in enumerate(classement, start=1):   # rang = 1, 2, 3...
            scores[numero] += 1 / (k + rang)    # le chunk gagne des points selon son rang

    resultats = list(scores.items())            # [(numéro, total), ...]
    resultats.sort(key=score_du_resultat, reverse=True)
    return resultats


if __name__ == "__main__":
    juge_bm25 = ["Alix", "Martin", "Chloé"]
    juge_dense = ["Jacky", "Alix", "Emma"]
    for candidat, score in fusion_rrf([juge_bm25, juge_dense]):
        print(f"{candidat:6} {score:.4f}")