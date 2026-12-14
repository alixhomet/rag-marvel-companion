
import csv
from pathlib import Path
from statistics import mean

RESULTS = Path("results/results.csv")
JUGEMENTS = Path("eval/jugements.csv")

# Lecture des résultats
with open(RESULTS, encoding="utf-8-sig", newline="") as fichier:
    lignes = list(csv.DictReader(fichier))

# Lecture des jugements
jugements = {}

with open(JUGEMENTS, encoding="utf-8-sig", newline="") as fichier:

    reader = csv.DictReader(fichier)

    for ligne in reader:

        identifiant = (ligne["niveau"], ligne["id"])

        if identifiant in jugements:
            raise ValueError(f"Jugement en double : {identifiant}")

        if ligne["correct"] not in ("0", "1"):
            raise ValueError(f"Jugement invalide : {identifiant}")

        jugements[identifiant] = int(ligne["correct"])


# Association des résultats aux jugements
for ligne in lignes:

    identifiant = (ligne["niveau"], ligne["id"])

    ligne["correct"] = jugements.get(identifiant)


def accuracy(lignes):

    if not lignes:
        return None

    return 100 * sum(ligne["correct"] for ligne in lignes) / len(lignes)


# Identification des niveaux disponibles
niveaux = sorted({ligne["niveau"] for ligne in lignes})

for niveau in niveaux:

    donnees = [
        ligne for ligne in lignes
        if ligne["niveau"] == niveau
    ]

    print(f"\n========== {niveau} ==========")
    print("Nombre de réponses :", len(donnees))

    nombre_notes = sum(
        ligne["correct"] is not None
        for ligne in donnees
    )

    print("Nombre de jugements :", nombre_notes)

    if nombre_notes != len(donnees):
        print("Notation incomplète.")
        continue

    print(f"Score global : {accuracy(donnees):.2f} %")

    # Accuracy factuelle
    factuelles = [
        ligne for ligne in donnees
        if ligne["type"] in ("doc", "multi")
    ]

    if factuelles:
        print(f"Accuracy factuelle : {accuracy(factuelles):.2f} %")

    # Résultats par catégorie
    categories = {
        "doc": "Accuracy documentaire",
        "multi": "Accuracy multi-sources",
        "sans_reponse": "Taux d'abstention",
        "ambigu": "Taux de clarification"
    }

    for categorie, nom in categories.items():

        groupe = [
            ligne for ligne in donnees
            if ligne["type"] == categorie
        ]

        if groupe:
            print(f"{nom} : {accuracy(groupe):.2f} %")

    # Métriques techniques
    tokens = [int(ligne["tokens"]) for ligne in donnees]
    latences = [float(ligne["latence"]) for ligne in donnees]

    print("Tokens totaux :", sum(tokens))
    print(f"Tokens moyens : {mean(tokens):.2f}")
    print(f"Latence moyenne : {mean(latences):.3f} s")
