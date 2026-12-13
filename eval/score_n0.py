import csv
from pathlib import Path

RESULTS = Path("results/results.csv")

# Identifiants des réponses jugées correctes
bonnes_reponses = {
    "doc_02",
    "doc_03",
    "doc_05",
    "doc_06",
    "doc_07",
    "doc_09",
    "doc_10",
    "doc_11",
    "doc_14",
    "doc_15",
    "doc_17",
    "doc_19",
    "multi_01",
    "multi_03",
    "multi_06",
    "sans_reponse_02",
    "sans_reponse_03",
    "sans_reponse_04",
    "sans_reponse_05",
    "ambigu_04",
    "ambigu_05"
}

# Lecture des résultats
with open(RESULTS, encoding="utf-8-sig", newline="") as fichier:
    reader = csv.DictReader(fichier)
    colonnes = reader.fieldnames
    lignes = list(reader)

# Notation du niveau N0
for ligne in lignes:
    if ligne["niveau"] == "N0":
        if ligne["id"] in bonnes_reponses:
            ligne["correct"] = 1
        else:
            ligne["correct"] = 0

# Sauvegarde dans un fichier temporaire
temporaire = RESULTS.with_suffix(".tmp")

with open(temporaire, "w", encoding="utf-8-sig", newline="") as fichier:
    writer = csv.DictWriter(fichier, fieldnames=colonnes)
    writer.writeheader()
    writer.writerows(lignes)

temporaire.replace(RESULTS)

print("Notation N0 enregistrée.")
print("Nombre de réussites :", len(bonnes_reponses))