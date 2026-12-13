import csv
from pathlib import Path
from statistics import mean

RESULTS = Path("results/results.csv")

# Lecture des résultats
with open(RESULTS, encoding="utf-8-sig", newline="") as fichier:
    lignes = list(csv.DictReader(fichier))


def accuracy(lignes):
    if not lignes:
        return None

    return 100 * sum(int(ligne["correct"]) for ligne in lignes) / len(lignes)


# Identification des niveaux disponibles
niveaux = sorted({ligne["niveau"] for ligne in lignes})

for niveau in niveaux:

    donnees = [
        ligne for ligne in lignes
        if ligne["niveau"] == niveau
    ]

    print(f"\n========== {niveau} ==========")
    print("Nombre de réponses :", len(donnees))

    if any(ligne["correct"] not in ("0", "1") for ligne in donnees):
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