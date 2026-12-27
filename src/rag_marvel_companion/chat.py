"""Discussion en direct avec un niveau de l'assistant, dans le terminal.

Usage :
  uv run src/rag_marvel_companion/chat.py N2     (N0, N1, N2 ou N3)
Taper la question puis Entrée. Taper "q" pour quitter.
Chaque question consomme 1 à 6 requêtes Groq.
"""
import sys

from rag_marvel_companion.n0 import n0
from rag_marvel_companion.n1 import n1
from rag_marvel_companion.n2 import n2
from rag_marvel_companion.n3 import n3

NIVEAUX = {"N0": n0, "N1": n1, "N2": n2, "N3": n3}


def afficher(resultat):
    print("\n" + resultat["reponse"])
    for citation in resultat.get("citations", []):
        if not citation.get("invalide"):
            print(f"  [{citation['numero']}] {citation['titre']} — {citation['section']}")
    if resultat.get("outils"):
        print("  Outils utilisés :", resultat["outils"])
    print(f"  ({resultat['tokens']} tokens, {resultat['latence']} s)\n")


def main():
    niveau = sys.argv[1].upper() if len(sys.argv) > 1 else "N2"
    if niveau not in NIVEAUX:
        print("Niveau inconnu : choisir N0, N1, N2 ou N3")
        return
    repondre = NIVEAUX[niveau]
    print(f"Marvel Companion — niveau {niveau}. Tape ta question (q pour quitter).\n")
    while True:
        question = input("Toi : ").strip()
        if question.lower() in ("q", "quit", "exit"):
            break
        if question:
            afficher(repondre(question))


if __name__ == "__main__":
    main()
