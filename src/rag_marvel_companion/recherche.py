"""Recherche hybride : BM25 + dense, fusionnés par RRF.

Une seule classe qui prépare tout une fois, puis renvoie les k meilleurs chunks
pour une question, selon le mode choisi ("bm25", "dense" ou "hybride").
"""
from sentence_transformers import SentenceTransformer

from rag_marvel_companion.bm25 import BM25, texte_a_indexer
from rag_marvel_companion.chunking import charger_chunks
from rag_marvel_companion.dense import NOM_MODELE, charger_ou_calculer_embeddings, rechercher_dense
from rag_marvel_companion.fusion import fusion_rrf

NB_CANDIDATS = 50   # nombre de chunks pris dans chaque classement avant la fusion


class Recherche:
    def __init__(self):
        """Prépare tout une seule fois : chunks, BM25, modèle et embeddings."""
        self.chunks = charger_chunks()
        self.bm25 = BM25([texte_a_indexer(c) for c in self.chunks])
        self.modele = SentenceTransformer(NOM_MODELE)
        self.embeddings = charger_ou_calculer_embeddings(self.modele, self.chunks)

    def rechercher(self, question, k=5, mode="hybride", question_en=None):
        """Renvoie les k meilleurs chunks (dictionnaires complets), du meilleur au moins bon.

        mode        : "bm25", "dense" ou "hybride"
        question_en : la question traduite en anglais (pour BM25, car le corpus est en anglais).
                      Si absente, BM25 utilise la question telle quelle.
        """
        requete_bm25 = question_en or question

        if mode == "bm25":
            resultats = self.bm25.rechercher(requete_bm25, k)

        elif mode == "dense":
            resultats = rechercher_dense(question, self.modele, self.embeddings, k)

        elif mode == "hybride":
            # 1. Chaque méthode donne son classement (seulement les numéros des chunks)
            classement_bm25 = [numero for numero, score in self.bm25.rechercher(requete_bm25, NB_CANDIDATS)]
            classement_dense = [numero for numero, score in
                                rechercher_dense(question, self.modele, self.embeddings, NB_CANDIDATS)]
            # 2. Fusion RRF des deux classements, on garde les k premiers
            resultats = fusion_rrf([classement_bm25, classement_dense])[:k]

        else:
            raise ValueError(f"Mode inconnu : {mode} (choisir bm25, dense ou hybride)")

        # Transformer les (numéro, score) en chunks complets
        passages = []
        for rang, (numero, score) in enumerate(resultats, start=1):
            passage = dict(self.chunks[numero])   # copie, pour ne pas modifier le chunk d'origine
            passage["numero"] = numero
            passage["rang"] = rang
            passage["score"] = round(score, 4)
            passages.append(passage)
        return passages


if __name__ == "__main__":
    recherche = Recherche()

    questions = [
        # (question en français, mots-clés anglais pour BM25)
        ("Quel est le lien entre Docteur Fatalis et les Quatre Fantastiques ?", "Doctor Doom Fantastic Four"),
        ("Pourquoi la moitié des êtres vivants disparaît-elle ?", "Thanos snap half of all life"),
    ]

    for question, question_en in questions:
        print(f"\n######## {question}")
        for mode in ["bm25", "dense", "hybride"]:
            print(f"--- {mode}")
            for p in recherche.rechercher(question, k=3, mode=mode):
                print(f"  {p['rang']}. {p['titre']} — {p['section']}")
        print("--- hybride + traduction anglaise pour BM25")
        for p in recherche.rechercher(question, k=3, mode="hybride", question_en=question_en):
            print(f"  {p['rang']}. {p['titre']} — {p['section']}")