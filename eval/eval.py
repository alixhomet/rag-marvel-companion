import json
import csv
import time

from pathlib import Path
from datetime import datetime
from groq import RateLimitError

from rag_marvel_companion.n0 import n0


TEST_SET = Path("eval/test_set.json")
RESULTS = Path("results/results.csv")
NIVEAU = "N0"

# Lecture du jeu de test
with open(TEST_SET, encoding="utf-8") as fichier:
    dataset = json.load(fichier)

cas = dataset["cas"]

# Création du dossier results
RESULTS.parent.mkdir(exist_ok=True)

colonnes = [
    "niveau",
    "id",
    "type",
    "question",
    "reponse_attendue",
    "reponse",
    "correct",
    "tokens",
    "latence",
    "finish_reason",
    "date"
]

# Identification des questions déjà traitées
deja_traites = set()

if RESULTS.exists():
    with open(RESULTS, encoding="utf-8-sig", newline="") as fichier:
        reader = csv.DictReader(fichier)

        if reader.fieldnames != colonnes:
            raise ValueError("Structure du CSV incompatible.")

        for ligne in reader:
            deja_traites.add((ligne["niveau"], ligne["id"]))

# Vérification de l'existence du CSV
nouveau_fichier = not RESULTS.exists()

# Écriture progressive des résultats
with open(RESULTS, "a", encoding="utf-8-sig", newline="") as fichier:

    writer = csv.DictWriter(fichier, fieldnames=colonnes)

    if nouveau_fichier:
        writer.writeheader()

    for i, test in enumerate(cas, start=1):

        identifiant = (NIVEAU, test["id"])

        if identifiant in deja_traites:
            print(f"[{i}/{len(cas)}] {test['id']} : déjà traité")
            continue

        print(f"\n[{i}/{len(cas)}] {test['id']}")
        print("Question :", test["question"])

        # Gestion des limites de l'API
        resultat = None

        for tentative in range(3):

            try:
                resultat = n0(test["question"])
                break

            except RateLimitError:
                print("Limite API atteinte.")

                if tentative < 2:
                    print("Nouvelle tentative dans 60 secondes.")
                    time.sleep(60)

        if resultat is None:
            print("Évaluation interrompue. Relance le script.")
            break

        writer.writerow({
            "niveau": NIVEAU,
            "id": test["id"],
            "type": test["type"],
            "question": test["question"],
            "reponse_attendue": test["reponse_attendue"],
            "reponse": resultat["reponse"],
            "correct": "",
            "tokens": resultat["tokens"],
            "latence": resultat["latence"],
            "finish_reason": resultat["finish_reason"],
            "date": datetime.now().isoformat()
        })

        fichier.flush()
        deja_traites.add(identifiant)

        print("Réponse :", resultat["reponse"])
        print("Tokens :", resultat["tokens"])
        print("Latence :", resultat["latence"])
        print("Fin de génération :", resultat["finish_reason"])
        print("-" * 50)

        time.sleep(5)

nombre_traites = sum(
    (NIVEAU, test["id"]) in deja_traites
    for test in cas
)

print(f"\nProgression : {nombre_traites}/{len(cas)}")

if nombre_traites == len(cas):
    print("Évaluation terminée.")
else:
    print("Évaluation incomplète.")

print("Résultats enregistrés dans :", RESULTS)