"""Calcule pass^3 pour un niveau évalué 3 fois (ex. N2 -> N2-1, N2-2, N2-3).

Un cas compte comme réussi au pass^3 seulement s'il est correct aux 3 essais.
Usage : uv run eval/pass3.py N2
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
FICHIER_JUGEMENTS = DOSSIER / "jugements.csv"
NB_ESSAIS = 3


def type_du_cas(identifiant):
    """doc_01 -> doc, sans_reponse_02 -> sans_reponse."""
    return identifiant.rsplit("_", 1)[0]


def main():
    if len(sys.argv) < 2:
        print("Usage : uv run eval/pass3.py N2")
        return
    niveau = sys.argv[1]
    essais = [f"{niveau}-{i}" for i in range(1, NB_ESSAIS + 1)]

    notes = defaultdict(dict)  # notes[id][essai] = 0 ou 1
    with open(FICHIER_JUGEMENTS, encoding="utf-8-sig", newline="") as f:
        for ligne in csv.DictReader(f):
            if ligne["niveau"] in essais and ligne["correct"] in ("0", "1"):
                notes[ligne["id"]][ligne["niveau"]] = int(ligne["correct"])

    for essai in essais:
        nb = sum(1 for cas in notes.values() if essai in cas)
        print(f"{essai} : {nb} cas notés")

    complets = {i: n for i, n in notes.items() if len(n) == NB_ESSAIS}
    if not complets:
        print("\nAucun cas noté sur les 3 essais : pass^3 impossible pour l'instant.")
        return

    par_type = defaultdict(list)
    for identifiant, n in complets.items():
        par_type[type_du_cas(identifiant)].append(n)

    print(f"\n========== {niveau} : pass^{NB_ESSAIS} ({len(complets)} cas) ==========")
    for nom, groupe in [("global", list(complets.values()))] + sorted(par_type.items()):
        reussis = sum(1 for n in groupe if all(n.values()))
        moyenne = sum(sum(n.values()) for n in groupe) / (NB_ESSAIS * len(groupe))
        print(f"{nom:<13} pass^3 : {100 * reussis / len(groupe):6.2f} %  ({reussis}/{len(groupe)})"
              f"   |  succès moyen par essai : {100 * moyenne:6.2f} %")

    instables = [i for i, n in sorted(complets.items()) if 0 < sum(n.values()) < NB_ESSAIS]
    print("\nCas instables (réussis à certains essais seulement) :", ", ".join(instables) or "aucun")


if __name__ == "__main__":
    main()
