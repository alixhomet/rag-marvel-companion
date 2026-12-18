"""Découpe les articles Wikipédia en chunks pour la recherche.

Entrée  : data/raw/docs.json
Sortie  : data/processed/chunks.json

Règles :
- un chunk fait TAILLE_MAX_MOTS mots au plus ;
- on coupe entre deux phrases, jamais au milieu ;
- un chunk ne mélange jamais deux sections ;
- chaque chunk garde son article, sa section et le lien vers la version figée.
"""
import json
import re
from pathlib import Path

TAILLE_MAX_MOTS = 200


def couper_paragraphe(texte, taille_max):
    """Découpe un texte en morceaux de taille_max mots au plus, en coupant entre les phrases."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)  # coupe après chaque . ! ? suivi d'un espace
    mots_courant = 0
    paragraphes = []          # morceaux terminés
    paragraphe_courant = []   # morceau en cours de construction

    for phrase in phrases:
        longueur_phrase = len(phrase.split())
        if paragraphe_courant and mots_courant + longueur_phrase > taille_max:
            paragraphes.append(" ".join(paragraphe_courant))
            paragraphe_courant = []
            mots_courant = 0
        paragraphe_courant.append(phrase)
        mots_courant += longueur_phrase

    if paragraphe_courant:
        paragraphes.append(" ".join(paragraphe_courant))

    return paragraphes


def construire_chunks(documents, taille_max=TAILLE_MAX_MOTS):
    """Regroupe les paragraphes de chaque article en chunks de taille_max mots au plus,
    sans jamais mélanger deux sections."""
    chunks = []

    for doc in documents:
        numero = 0                 # numéro du chunk dans cet article
        boite = []                 # morceaux de texte en attente
        mots_boite = 0             # nombre de mots dans la boîte
        section_boite = None       # section des morceaux dans la boîte

        for paragraphe in doc["sections"]:
            # Un paragraphe trop long devient plusieurs morceaux
            for morceau in couper_paragraphe(paragraphe["texte"], taille_max):
                longueur = len(morceau.split())
                change_de_section = paragraphe["section"] != section_boite
                deborde = mots_boite + longueur > taille_max

                # Fermer la boîte si elle n'est pas vide et que (section différente OU ça déborde)
                if boite and (change_de_section or deborde):
                    chunks.append({
                        "id": f"wp{doc['revid']}_{numero}",
                        "titre": doc["titre"],
                        "section": section_boite,
                        "url": doc["url"],
                        "texte": " ".join(boite),
                    })
                    numero += 1
                    boite = []
                    mots_boite = 0

                # Ajouter le morceau dans la boîte
                boite.append(morceau)
                mots_boite += longueur
                section_boite = paragraphe["section"]

        # Fin de l'article : fermer la dernière boîte
        if boite:
            chunks.append({
                "id": f"wp{doc['revid']}_{numero}",
                "titre": doc["titre"],
                "section": section_boite,
                "url": doc["url"],
                "texte": " ".join(boite),
            })

    return chunks


def charger_chunks(chemin="data/processed/chunks.json"):
    """Relit les chunks sauvegardés (servira au BM25 et à la recherche dense)."""
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


if __name__ == "__main__":
    documents = json.loads(Path("data/raw/docs.json").read_text(encoding="utf-8"))["documents"]
    chunks = construire_chunks(documents)

    # Statistiques
    longueurs = [len(c["texte"].split()) for c in chunks]
    print(f"{len(documents)} articles -> {len(chunks)} chunks")
    print(f"Taille : moyenne {sum(longueurs) // len(longueurs)} mots, "
          f"min {min(longueurs)}, max {max(longueurs)}")

      # Sauvegarde
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    Path("data/processed/chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("Chunks sauvegardés dans data/processed/chunks.json")