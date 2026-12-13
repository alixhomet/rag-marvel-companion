
import json
import unicodedata

with open("data/raw/docs.json", encoding="utf-8") as f:
    docs = json.load(f)

with open("data/raw/films.json", encoding="utf-8") as f:
    films = json.load(f)

def normaliser(texte):
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")

corpus = []

for doc in docs["documents"]:
    for section in doc["sections"]:
        corpus.append(normaliser(section["texte"]))

films_data = films["films"]

print("=== DOOMSDAY ===")
for film in films_data:
    if "doomsday" in normaliser(film["titre"]):
        print(film)

print("\n=== RECHERCHE DANS LES DOCUMENTS ===")

termes = [
    "marketing budget",
    "budget marketing",
    "pathé le mans",
    "billets vendus",
    "premiere scene",
    "black panther",
]

for terme in termes:
    occurrences = sum(texte.count(normaliser(terme)) for texte in corpus)
    print(f"{terme} : {occurrences} occurrence(s)")


print("\n=== CONTEXTE MARKETING BUDGET ===")

for texte in corpus:
    position = texte.find("marketing budget")
    if position != -1:
        print(texte[max(0, position - 200):position + 300])
        print("---")