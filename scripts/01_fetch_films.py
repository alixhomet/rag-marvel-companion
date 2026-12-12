"""Récupère les films du MCU depuis Wikidata -> data/raw/films.json"""
import json
from datetime import date
from pathlib import Path

import requests

QUERY = """
SELECT ?films ?filmsLabel (MIN(?date) AS ?sortie) (MIN(?duree) AS ?duree_min)
WHERE {
  ?films wdt:P31 wd:Q11424 ;      # un film
         wdt:P1434 wd:Q642878 .   # du MCU (Marvel Cinematic Universe)

  OPTIONAL { ?films wdt:P577 ?date . }
  OPTIONAL { ?films wdt:P2047 ?duree . }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
}
GROUP BY ?films ?filmsLabel
ORDER BY ?sortie
"""

# Corrections manuelles 
A_EXCLURE = {"Q113471777"}              # No Way Home "More Fun Stuff" : version longue, doublon
CORRECTIONS_DATE = {"Q22665878": "2017-10-25"}  # Ragnarok : Wikidata a une date "2017" seule -> 2017-01-01 alors qu'il a été parut en Octobre


# 1 Appel API
response = requests.get("https://query.wikidata.org/sparql",
                         params={"query": QUERY, "format": "json"}, 
                         headers={"User-Agent": "MarvelCompanion/0.1 (projet ECE)"})
response.raise_for_status() # plante si la requête a échoué ( autre que 200)

donnees = response.json()
films = donnees['results']['bindings']


# 2 Nettoyage des données
films_propres = []
for film in films:
    titre = film["filmsLabel"]["value"]
    qid = film["films"]["value"].split("/")[-1]
    if qid in A_EXCLURE: # On enlève spider man en double 
        continue
    duree = int(float(film["duree_min"]["value"])) if "duree_min" in film else None
    date_sortie = film["sortie"]["value"][:10] if "sortie" in film else None
    date_sortie = CORRECTIONS_DATE.get(qid, date_sortie)  # applique la correction si besoin

    films_propres.append(
        {
            "titre": titre,
            "qid": qid,
            "duree_min": duree,
            "date_sortie": date_sortie
        }
    )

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

print(f"Récupération terminée : {len(films_propres)} films récupérés et sauvegardés dans data/raw/films.json")