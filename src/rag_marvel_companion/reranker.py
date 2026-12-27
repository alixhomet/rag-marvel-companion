"""Reranking (N3) : un cross-encoder relit les candidats de la recherche hybride.

Bi-encodeur (dense.py)   : question et passage encodés SÉPARÉMENT, puis cosinus. Rapide,
                           mais le modèle ne voit jamais la question et le passage ensemble.
Cross-encodeur (ici)     : la paire (question, passage) passe DANS LE MÊME modèle, qui lit les
                           deux textes en même temps. Beaucoup plus précis, mais lent : on ne
                           l'applique donc qu'aux NB_CANDIDATS meilleurs chunks de l'hybride.

Modèle multilingue (entraîné sur mMARCO) : la question est en français, les chunks en anglais.
"""
from sentence_transformers import CrossEncoder

NOM_MODELE_RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
NB_CANDIDATS = 20   # chunks de l'hybride relus par le cross-encoder


class Reranker:
    def __init__(self):
        self.modele = CrossEncoder(NOM_MODELE_RERANKER)

    def reordonner(self, question, passages, k=5):
        """Rescore chaque passage avec le cross-encoder et garde les k meilleurs."""
        paires = []
        for p in passages:
            paires.append((question, f"{p['titre']} — {p['section']}. {p['texte']}"))
        scores = self.modele.predict(paires)

        for p, score in zip(passages, scores):
            p["rang_hybride"] = p["rang"]
            p["score_reranker"] = round(float(score), 4)

        tries = sorted(passages, key=score_reranker, reverse=True)[:k]
        for rang, p in enumerate(tries, start=1):
            p["rang"] = rang
        return tries


def score_reranker(passage):
    return passage["score_reranker"]


if __name__ == "__main__":
    from rag_marvel_companion.recherche import Recherche

    recherche = Recherche()
    reranker = Reranker()
    for question, question_en in [
        ("Quel est le lien entre Docteur Fatalis et les Quatre Fantastiques ?", "Doctor Doom Fantastic Four"),
        ("Qui décapite Thanos lors de la première confrontation dans Avengers: Endgame ?",
         "Thanos beheads Avengers Endgame"),
    ]:
        candidats = recherche.rechercher(question, k=NB_CANDIDATS, question_en=question_en)
        print(f"\n######## {question}")
        print("--- hybride (top 5)")
        for p in candidats[:5]:
            print(f"  {p['rang']}. {p['titre']} — {p['section']}")
        print("--- hybride + reranker (top 5)")
        for p in reranker.reordonner(question, candidats, k=5):
            print(f"  {p['rang']}. {p['titre']} — {p['section']}  (avant : rang {p['rang_hybride']})")
