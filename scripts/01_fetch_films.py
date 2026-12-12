"""Récupère les films du MCU depuis Wikidata -> data/raw/films.json"""
import json
from datetime import date
from pathlib import Path

import requests

QUERY = """
SELECT ?films ?filmsLabel ?enwiki (MIN(?date) AS ?sortie) (MIN(?duree) AS ?duree_min)
WHERE {
  ?films wdt:P31 wd:Q11424 ;      # un film
         wdt:P1434 wd:Q642878 .   # du MCU (Marvel Cinematic Universe)

  OPTIONAL { ?films wdt:P577 ?date . }
  OPTIONAL { ?films wdt:P2047 ?duree . }

  # Titre de l'article Wikipédia anglais qui parle de ce film
  OPTIONAL { ?article schema:about ?films ;
                      schema:isPartOf <https://en.wikipedia.org/> ;
                      schema:name ?enwiki . }

  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
}
GROUP BY ?films ?filmsLabel ?enwiki
ORDER BY ?sortie
"""

# Corrections manuelles
A_EXCLURE = {"Q113471777"}                      # No Way Home "More Fun Stuff" : version longue, doublon
CORRECTIONS_DATE = {"Q22665878": "2017-10-25"}  # Ragnarok : Wikidata a une date "2017" seule -> 2017-01-01 alors qu'il est paru en octobre

# Films du MCU absents de la requête (P1434 non renseigné sur Wikidata)
FILMS_AJOUTES = [
    {
        "titre": "Spider-Man: Brand New Day",
        "qid": "Q113244935",
        "duree_min": 145,
        "date_sortie": "2026-07-31",
        "wikipedia": "Spider-Man: Brand New Day",
    },
]


def date_du_film(film):
    """Sert à trier les films par date de sortie."""
    return film["date_sortie"]


# 1 Appel API
response = requests.get(
    "https://query.wikidata.org/sparql",
    params={"query": QUERY, "format": "json"},
    headers={"User-Agent": "MarvelCompanion/0.1 (projet ECE)"},
    timeout=60,
)
response.raise_for_status()  # plante si la requête a échoué (autre que 200)

donnees = response.json()
films = donnees["results"]["bindings"]


# 2 Nettoyage des données
films_propres = []
for film in films:
    titre = film["filmsLabel"]["value"]
    qid = film["films"]["value"].split("/")[-1]
    if qid in A_EXCLURE:  # on enlève Spider-Man en double
        continue
    duree = int(float(film["duree_min"]["value"])) if "duree_min" in film else None
    date_sortie = film["sortie"]["value"][:10] if "sortie" in film else None
    date_sortie = CORRECTIONS_DATE.get(qid, date_sortie)  # applique la correction si besoin
    wikipedia = film["enwiki"]["value"] if "enwiki" in film else None

    films_propres.append(
        {
            "titre": titre,
            "qid": qid,
            "duree_min": duree,
            "date_sortie": date_sortie,
            "wikipedia": wikipedia,
        }
    )

# Ajout des films manquants, puis tri par date (après les corrections)
films_propres.extend(FILMS_AJOUTES)
films_propres.sort(key=date_du_film)


# 3 Sauvegarde dans un fichier
resultat = {
    "source": "Wikidata (https://www.wikidata.org)",
    "licence": "CC0",
    "recupere_le": date.today().isoformat(),
    "films": films_propres,
}
Path("data/raw").mkdir(parents=True, exist_ok=True)
Path("data/raw/films.json").write_text(
    json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"Récupération terminée : {len(films_propres)} films sauvegardés dans data/raw/films.json")

# Vérification : films sans article Wikipédia
sans_article = [f["titre"] for f in films_propres if not f["wikipedia"]]
if sans_article:
    print("Films sans article Wikipédia :", sans_article)