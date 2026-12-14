
import json
from collections import Counter

with open("eval/test_set.json", encoding="utf-8") as f:
    test_set = json.load(f)

with open("data/raw/docs.json", encoding="utf-8") as f:
    corpus = json.load(f)

with open("data/raw/films.json", encoding="utf-8") as f:
    data_films = json.load(f)


# 1. Vérification de la structure du jeu de test

cas_tests = test_set["cas"]

repartition = Counter(cas["type"] for cas in cas_tests)

assert len(cas_tests) == 40
assert len({cas["id"] for cas in cas_tests}) == 40

assert repartition == {
    "doc": 20,
    "multi": 10,
    "sans_reponse": 5,
    "ambigu": 5
}

print("=== STRUCTURE DU JEU DE TEST ===")
print("Version :", test_set["version"])
print("Nombre de cas :", len(cas_tests))
print("Répartition :", dict(repartition))


# 2. Vérification des sources documentaires

documents = {}

for doc in corpus["documents"]:
    documents[doc["titre"]] = doc

valides_doc = 0
erreurs_doc = 0

print("\n=== SOURCES DOCUMENTAIRES ===")

for cas in cas_tests:

    if cas["type"] != "doc":
        continue

    for source in cas["sources"]:

        titre = source["titre"]
        section = source["section"]
        ancre = source["ancre"]

        trouve = False

        if titre in documents:

            for passage in documents[titre]["sections"]:

                if passage["section"] == section:

                    if ancre in passage["texte"]:
                        trouve = True

        if trouve:
            print(cas["id"], "OK")
            valides_doc += 1

        else:
            print(cas["id"], "ERREUR", titre)
            erreurs_doc += 1

print("Sources valides :", valides_doc)
print("Erreurs :", erreurs_doc)


# 3. Vérification des questions multi-sources

films = {}

for film in data_films["films"]:
    films[film["qid"]] = film["duree_min"]

valides_multi = 0
erreurs_multi = 0

print("\n=== QUESTIONS MULTI-SOURCES ===")

for cas in cas_tests:

    if cas["type"] != "multi":
        continue

    correct = True

    # Programmes de visionnage
    if "contrainte_duree_min" in cas:

        limite = cas["contrainte_duree_min"]
        date_apres = cas["films_autorises_apres"]
        date_avant = cas["films_autorises_avant"]

        films_eligibles = []

        for film in data_films["films"]:

            duree = film["duree_min"]
            date_sortie = film["date_sortie"]

            if not isinstance(duree, (int, float)):
                continue

            if duree <= 0 or not date_sortie:
                continue

            if date_apres and date_sortie <= date_apres:
                continue

            if date_sortie >= date_avant:
                continue

            if duree <= limite:
                films_eligibles.append(film)

        source_valide = any(
            source.get("fichier") == "data/raw/films.json"
            for source in cas["sources"]
        )

        correct = (
            limite > 0
            and source_valide
            and bool(films_eligibles)
        )

        print(
            cas["id"],
            "- Films éligibles :", len(films_eligibles),
            "- Limite :", limite, "minutes"
        )

    # Questions de calcul classiques
    else:

        for source in cas["sources"]:

            qid = source["qid"]
            duree_attendue = source["duree_min"]

            if qid not in films:
                correct = False

            elif films[qid] != duree_attendue:
                correct = False

    if correct:
        print(cas["id"], "OK")
        valides_multi += 1

    else:
        print(cas["id"], "ERREUR")
        erreurs_multi += 1


# 4. Bilan

print("\n=== BILAN ===")
print("Sources documentaires valides :", valides_doc)
print("Cas multi valides :", valides_multi)

total_erreurs = erreurs_doc + erreurs_multi

print("Nombre total d'erreurs :", total_erreurs)

if total_erreurs:
    raise SystemExit(1)

print("Vérification terminée avec succès.")
