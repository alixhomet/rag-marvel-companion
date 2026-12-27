"""Comparaison cas par cas entre deux niveaux (consigne : cas améliorés / dégradés).

Usage :
  uv run eval/comparaison.py              -> N0→N1, N1→N2-1, N1→N3-1 (si notés)
  uv run eval/comparaison.py N1 N3-1      -> une paire précise
"""
import csv
import sys
from pathlib import Path

JUGEMENTS = Path(__file__).resolve().parent / "jugements.csv"
PAIRES_PAR_DEFAUT = [("N0", "N1"), ("N1", "N2-1"), ("N1", "N3-1"), ("N2-1", "N3-1")]


def lire_notes():
    notes = {}
    with open(JUGEMENTS, encoding="utf-8-sig", newline="") as f:
        for ligne in csv.DictReader(f):
            if ligne["correct"] in ("0", "1"):
                notes.setdefault(ligne["niveau"], {})[ligne["id"]] = int(ligne["correct"])
    return notes


def comparer(notes, avant, apres):
    if avant not in notes or apres not in notes:
        print(f"{avant} → {apres} : pas encore noté")
        return
    communs = sorted(set(notes[avant]) & set(notes[apres]))
    ameliores = [i for i in communs if notes[avant][i] == 0 and notes[apres][i] == 1]
    degrades = [i for i in communs if notes[avant][i] == 1 and notes[apres][i] == 0]
    stables_ok = sum(1 for i in communs if notes[avant][i] == notes[apres][i] == 1)
    stables_ko = sum(1 for i in communs if notes[avant][i] == notes[apres][i] == 0)
    print(f"\n===== {avant} → {apres} ({len(communs)} cas) =====")
    print(f"Améliorés : {len(ameliores):2d}  {', '.join(ameliores)}")
    print(f"Dégradés  : {len(degrades):2d}  {', '.join(degrades)}")
    print(f"Stables   : {stables_ok} toujours justes, {stables_ko} toujours faux")


def main():
    notes = lire_notes()
    paires = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else PAIRES_PAR_DEFAUT
    for avant, apres in paires:
        comparer(notes, avant, apres)


if __name__ == "__main__":
    main()
