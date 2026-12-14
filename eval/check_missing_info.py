
import json
import unicodedata

with open("data/raw/docs.json", encoding="utf-8") as f:
    docs = json.load(f)

with open("data/raw/films.json", encoding="utf-8") as f:
    films = json.load(f)


def normaliser(texte):

    texte = unicodedata.normalize("NFD", texte.lower())

    return "".join(
        c for c in texte
        if unicodedata.category(c) != "Mn"
    )


corpus = []

for doc in docs["documents"]:

    for section in doc["sections"]:

        corpus.append(normaliser(section["texte"]))


# 1. Vérification des données structurées

print("=== DOOMSDAY ===")

for film in films["films"]:

    if "doomsday" in normaliser(film["titre"]):
        print(film)


# 2. Recherche d'informations potentiellement absentes

print("\n=== RECHERCHE DANS LES DOCUMENTS ===")

termes = [
    "marketing budget",
    "budget marketing",
    "pathé le mans",
    "billets vendus",
    "premiere scene",
]

for terme in termes:

    occurrences = sum(
        texte.count(normaliser(terme))
        for texte in corpus
    )

    print(f"{terme} : {occurrences} occurrence(s)")


# 3. Inspection du contexte des budgets marketing

print("\n=== CONTEXTE MARKETING BUDGET ===")

for texte in corpus:

    position = texte.find("marketing budget")

    if position != -1:

        print(texte[max(0, position - 200):position + 300])
        print("---")


# 4. Inspection des documents sur Doomsday

print("\n=== DOCUMENTS SUR DOOMSDAY ===")

for doc in docs["documents"]:

    if "doomsday" not in normaliser(doc["titre"]):
        continue

    print("\nDocument :", doc["titre"])

    for section in doc["sections"]:

        print("\nSection :", section["section"])
        print(section["texte"])
        print("---")


print("\n=== CONCLUSION ===")
print("Une vérification manuelle reste nécessaire.")
print("L'absence de mots-clés ne prouve pas l'absence d'information.")
