"""Recherche dense : embeddings multilingues (question en français -> passages en anglais).

Modèle : intfloat/multilingual-e5-small.
Ce modèle demande un préfixe : "query: " pour la question, "passage: " pour les chunks.
"""
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from rag_marvel_companion.bm25 import texte_a_indexer
from rag_marvel_companion.chunking import charger_chunks

NOM_MODELE = "intfloat/multilingual-e5-small"
CHEMIN_EMBEDDINGS = Path("data/processed/embeddings.npy")


def charger_ou_calculer_embeddings(modele, chunks):
    """Recharge les embeddings s'ils existent sinon les calcule (long) et les sauvegarde."""
    if CHEMIN_EMBEDDINGS.exists():
        embeddings = np.load(CHEMIN_EMBEDDINGS)
        if len(embeddings) == len(chunks):     # sécurité : mêmes chunks qu'au calcul
            return embeddings
        print("Les chunks ont changé : on recalcule les embeddings.")

    textes = ["passage: " + texte_a_indexer(chunk) for chunk in chunks]
    embeddings = modele.encode(textes, normalize_embeddings=True, show_progress_bar=True)
    CHEMIN_EMBEDDINGS.parent.mkdir(parents=True, exist_ok=True)
    np.save(CHEMIN_EMBEDDINGS, embeddings)
    return embeddings


def rechercher_dense(question, modele, embeddings, k=5):
    """Les k chunks les plus proches de la question : liste de (numéro, similarité)."""
    vecteur_question = modele.encode("query: " + question, normalize_embeddings=True)
    similarites = embeddings @ vecteur_question          # (5310,) : une similarité par chunk

    meilleurs = np.argsort(similarites)[::-1][:k]        # tri croissant -> inversé -> k premiers
    return [(int(numero), float(similarites[numero])) for numero in meilleurs]


if __name__ == "__main__":
    
    modele = SentenceTransformer(NOM_MODELE)
    chunks = charger_chunks()
    embeddings = charger_ou_calculer_embeddings(modele, chunks)
    print("Embeddings :", embeddings.shape)

    # Questions de test, inventées, en français
    questions = [
        "Quel est le lien entre Docteur Fatalis et les Quatre Fantastiques ?",
        "Pourquoi la moitié des êtres vivants disparaît-elle ?",
        "Qui a réalisé le premier Iron Man ?",
    ]
    for question in questions:
        print(f"\nQ : {question}")
        for numero, score in rechercher_dense(question, modele, embeddings, k=3):
            c = chunks[numero]
            print(f"  {score:.3f}  {c['titre']} — {c['section']}")