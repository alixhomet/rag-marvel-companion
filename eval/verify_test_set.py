import json

with open("eval/test_set.json", encoding="utf-8") as f:
    test_set = json.load(f)

with open("data/raw/docs.json", encoding="utf-8") as f:
    corpus = json.load(f)

documents = {}

for doc in corpus["documents"]:
    documents[doc["titre"]] = doc

valides = 0
erreurs = 0

for cas in test_set["cas"]:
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
            valides += 1
        else:
            print(cas["id"], "ERREUR", titre)
            erreurs += 1

print("\nSources valides :", valides)
print("Erreurs :", erreurs)


# Vérification des questions multi-étapes

with open("data/raw/films.json", encoding="utf-8") as f:
    data_films = json.load(f)

films = {}

for film in data_films["films"]:
    films[film["qid"]] = film["duree_min"]

valides = 0
erreurs = 0

for cas in test_set["cas"]:
    if cas["type"] != "multi":
        continue

    correct = True

    for source in cas["sources"]:
        qid = source["qid"]
        duree_attendue = source["duree_min"]

        if films.get(qid) != duree_attendue:
            correct = False

    if correct:
        print(cas["id"], "OK")
        valides += 1
    else:
        print(cas["id"], "ERREUR")
        erreurs += 1

print("\nCas multi valides :", valides)
print("Erreurs :", erreurs)