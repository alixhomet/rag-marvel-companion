import json
import csv
import time
import sys

from pathlib import Path
from datetime import datetime
from groq import APIConnectionError, APITimeoutError, RateLimitError

from rag_marvel_companion.n0 import n0
from rag_marvel_companion.n1 import n1
from rag_marvel_companion.n2 import n2
from rag_marvel_companion.n3 import n3

TEST_SET = Path("eval/test_set.json")
RESULTS = Path("results/results.csv")

# Sélection du niveau
NIVEAU = sys.argv[1].upper() if len(sys.argv) > 1 else "N0"

FONCTIONS = {
    "N0": n0,
    "N1": n1,
    "N2-1": n2,   # 3 essais de l'agent pour le pass^3
    "N2-2": n2,
    "N2-3": n2,
    "N3-1": n3,   # N1 + reranking cross-encoder, 3 essais pour le pass^3
    "N3-2": n3,
    "N3-3": n3,
}

if NIVEAU not in FONCTIONS:
    raise ValueError(f"Niveau non disponible : {NIVEAU}")

repondre_niveau = FONCTIONS[NIVEAU]

# Lecture du jeu de test
with open(TEST_SET, encoding="utf-8") as fichier:
    dataset = json.load(fichier)

cas = dataset["cas"]

RESULTS.parent.mkdir(exist_ok=True)

# Structure du CSV
colonnes = [
    "niveau",
    "id",
    "type",
    "question",
    "reponse_attendue",
    "reponse",
    "tokens",
    "latence",
    "finish_reason",
    "passages",
    "citations",
    "date"
]

# Identification des questions déjà traitées
deja_traites = set()

if RESULTS.exists():

    with open(RESULTS, encoding="utf-8-sig", newline="") as fichier:
        reader = csv.DictReader(fichier)
        anciennes_colonnes = reader.fieldnames
        lignes = list(reader)

    # Migration de l'ancienne structure
    if anciennes_colonnes != colonnes:

        structure_attendue = set(colonnes) - {
            "passages", "citations"
        }

        if set(anciennes_colonnes or []) != structure_attendue | {"correct"}:
            raise ValueError("Structure du CSV incompatible.")

        if not Path("eval/jugements.csv").exists():
            raise ValueError("Créer jugements.csv avant la migration.")

        for ligne in lignes:
            ligne.pop("correct", None)
            ligne["passages"] = ""
            ligne["citations"] = ""

        temp = RESULTS.with_suffix(".tmp")

        with open(temp, "w", encoding="utf-8", newline="") as fichier:
            writer = csv.DictWriter(fichier, fieldnames=colonnes)
            writer.writeheader()
            writer.writerows(lignes)

        temp.replace(RESULTS)

        print("Structure du CSV mise à jour.")
        print("Résultats conservés :", len(lignes))

    for ligne in lignes:
        deja_traites.add((ligne["niveau"], ligne["id"]))

nouveau_fichier = not RESULTS.exists()

# Écriture progressive des résultats
with open(RESULTS, "a", encoding="utf-8", newline="") as fichier:

    writer = csv.DictWriter(fichier, fieldnames=colonnes)

    if nouveau_fichier:
        writer.writeheader()

    for i, test in enumerate(cas, start=1):

        identifiant = (NIVEAU, test["id"])

        if identifiant in deja_traites:
            print(f"[{i}/{len(cas)}] {test['id']} : déjà traité")
            continue

        print(f"\n[{i}/{len(cas)}] {test['id']}")
        print("Niveau :", NIVEAU)
        print("Question :", test["question"])

        resultat = None

        # Gestion des limites de l'API
        for tentative in range(3):

            try:
                resultat = repondre_niveau(test["question"])
                break

            except (RateLimitError, APIConnectionError, APITimeoutError):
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
            "tokens": resultat["tokens"],
            "latence": resultat["latence"],
            "finish_reason": resultat["finish_reason"],
            "passages": json.dumps(
                resultat["passages"], ensure_ascii=False
            ) if "passages" in resultat else "",
            "citations": json.dumps(
                resultat["citations"], ensure_ascii=False
            ) if "citations" in resultat else "",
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

print(f"\nNiveau : {NIVEAU}")
print(f"Progression : {nombre_traites}/{len(cas)}")

if nombre_traites == len(cas):
    print("Évaluation terminée.")
else:
    print("Évaluation incomplète.")

print("Résultats enregistrés dans :", RESULTS)
