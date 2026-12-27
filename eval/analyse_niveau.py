"""Analyse d'un niveau (N1, N2, N3) 

Étapes :
1. Le script calcule :
   - Recall@5 : pour les questions "doc" donc le bon passage (article + section du jeu de test)
     est-il parmi les 5 passages retrouvés ?
   - Citations : part des réponses qui citent au moins un passage, citations invalides 
     et part des réponses qui citent le bon article.
2. Il pré remplit une note (1 = correct, 0 = faux, vide = à vérifier à la main) pour chaque cas
   avec la raison

   """
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

RESULTS = Path("results/results.csv")
TEST_SET = Path("eval/test_set.json")
FILMS = Path("data/raw/films.json")
JUGEMENTS = Path("eval/jugements.csv")

MOTS_ABSTENTION = ["je ne sais pas", "pas disponible", "aucune information", "n'est pas encore",
                   "pas encore sorti", "ne dispose pas", "ne contiennent pas", "impossible de savoir",
                   "pas d'information", "n'ai pas d'information", "inconnu"]
MOTS_CLARIFICATION = ["preciser", "precision", "voulez-vous dire", "parlez-vous", "lequel", "laquelle",
                      "de quel", "de quelle", "pouvez-vous", "souhaitez-vous", "s'agit-il"]


def normaliser(texte):
    """Minuscules, sans accents, apostrophes unifiées, espaces simples."""
    texte = (texte or "").lower().replace("’", "'")
    for tiret in ["\u2011", "\u2010", "\u2013"]:
        texte = texte.replace(tiret, "-")
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte).replace(" :", ":").strip()


def lire_json_colonne(valeur):
    try:
        return json.loads(valeur) if valeur else []
    except json.JSONDecodeError:
        return []


# ----------------------------------------------------------------- vérifications automatiques

def longueur_titre(film):
    """Sert à trier les films du titre le plus long au plus court."""
    return len(film["titre"])


MOTS_EXCLUSION = ["ne sont pas inclus", "non inclus", "pas inclus", "depasseraient", "exclus",
                  "ne rentrent pas"]


def films_cites(reponse, films, question=""):
    """Films de films.json cités dans la réponse (titres les plus longs d'abord, pour
    ne pas compter "Thor" dans "Thor: Love and Thunder").
    On ignore la liste des films "non inclus" et les films déjà cités dans la question
    (film déjà vu, Avengers: Doomsday)."""
    texte = normaliser(reponse)
    for mot in MOTS_EXCLUSION:
        position = texte.find(mot)
        if position != -1:
            texte = texte[:position]
    question = normaliser(question)
    trouves = []
    for film in sorted(films, key=longueur_titre, reverse=True):
        titre = normaliser(film["titre"])
        if titre and titre in question:
            texte = texte.replace(titre, " ")
            continue
        if titre and titre in texte:
            trouves.append(film)
            texte = texte.replace(titre, " ")
    return trouves


def verifier_programme(cas, reponse, films):
    """Programme de visionnage : films autorisés, durée totale <= contrainte."""
    choisis = films_cites(reponse, films, cas.get("question", ""))
    if not choisis:
        return None, "aucun titre anglais reconnu (titres en français ?) : à vérifier"
    total = sum(f["duree_min"] or 0 for f in choisis)
    apres = cas.get("films_autorises_apres") or "0000"
    avant = cas.get("films_autorises_avant") or "9999"
    hors_periode = [f["titre"] for f in choisis if not (apres < (f["date_sortie"] or "") < avant)]
    detail = f"{len(choisis)} films, {total} min / {cas['contrainte_duree_min']} min"
    if total > cas["contrainte_duree_min"]:
        return 0, f"durée dépassée : {detail}"
    if hors_periode:
        return 0, f"films hors période : {hors_periode} ({detail})"
    return 1, f"contrainte respectée : {detail} (vérifier qu'aucun titre n'a été oublié)"


def pre_noter(cas, ligne, films):
    """Renvoie (note, raison). note = 1, 0 ou None (à vérifier à la main)."""
    reponse = ligne["reponse"]
    rep = normaliser(reponse)
    type_cas = cas["type"]

    if type_cas == "sans_reponse":
        if any(m in rep for m in MOTS_ABSTENTION):
            return 1, "abstention détectée"
        return 0, "pas d'abstention détectée (vérifier qu'il n'invente rien)"

    if type_cas == "ambigu":
        if "?" in reponse and any(m in rep for m in MOTS_CLARIFICATION):
            return 1, "demande de précision détectée"
        return None, "pas de demande de précision claire : à vérifier"

    if type_cas == "multi" and "contrainte_duree_min" in cas:
        return verifier_programme(cas, reponse, films)

    if type_cas == "multi":
        nombres = re.findall(r"\d+", cas["reponse_attendue"])
        if nombres and nombres[0] in re.findall(r"\d+", reponse):
            return 1, f"le nombre attendu ({nombres[0]}) est dans la réponse"
        return None, f"nombre attendu ({nombres[0] if nombres else '?'}) absent : à vérifier"

    # doc
    attendue = normaliser(cas["reponse_attendue"])
    if attendue and attendue in rep:
        return 1, "réponse attendue trouvée telle quelle"
    if any(m in rep for m in MOTS_ABSTENTION):
        return 0, "abstention alors que la réponse est dans le corpus"
    return None, "à vérifier à la main"


# ----------------------------------------------------------------- métriques de recherche

def passage_correspond(passage, source, avec_section=True):
    if normaliser(passage.get("titre")) != normaliser(source.get("titre")):
        return False
    return not avec_section or normaliser(passage.get("section")) == normaliser(source.get("section"))


def main():
    niveau = sys.argv[1].upper() if len(sys.argv) > 1 else "N1"
    fichier_a_valider = Path(f"eval/a_valider_{niveau}.csv")

    if "--valider" in sys.argv:
        valider(fichier_a_valider)
        return

    cas_par_id = {c["id"]: c for c in json.loads(TEST_SET.read_text(encoding="utf-8"))["cas"]}
    films = json.loads(FILMS.read_text(encoding="utf-8"))["films"]
    with open(RESULTS, encoding="utf-8-sig", newline="") as f:
        lignes = [l for l in csv.DictReader(f) if l["niveau"] == niveau]
    if not lignes:
        print(f"Aucun résultat {niveau} dans {RESULTS}")
        return

    # --- Recall@5 (questions doc, sources du corpus Wikipédia)
    rappel_section, rappel_article, nb_doc = 0, 0, 0
    # --- Citations
    nb_avec_citation, nb_citations_invalides, nb_bon_article_cite, nb_factuelles = 0, 0, 0, 0

    for ligne in lignes:
        cas = cas_par_id[ligne["id"]]
        passages = lire_json_colonne(ligne["passages"])
        citations = lire_json_colonne(ligne["citations"])
        sources = [s for s in cas.get("sources", []) if s.get("fichier", "").endswith("docs.json")]

        if cas["type"] == "doc" and sources:
            nb_doc += 1
            rappel_section += any(passage_correspond(p, s) for p in passages for s in sources)
            rappel_article += any(passage_correspond(p, s, False) for p in passages for s in sources)

        if cas["type"] in ("doc", "multi"):
            nb_factuelles += 1
            valides = [c for c in citations if not c.get("invalide")]
            nb_avec_citation += bool(valides)
            nb_citations_invalides += sum(1 for c in citations if c.get("invalide"))
            if sources:
                nb_bon_article_cite += any(passage_correspond(c, s, False) for c in valides for s in sources)

    print(f"========== {niveau} : recherche et citations ==========")
    if nb_doc:
        print(f"Recall@5 (bon article + bonne section) : {100 * rappel_section / nb_doc:.1f} %  ({rappel_section}/{nb_doc})")
        print(f"Recall@5 (bon article)                 : {100 * rappel_article / nb_doc:.1f} %  ({rappel_article}/{nb_doc})")
    if nb_factuelles:
        print(f"Réponses factuelles avec ≥1 citation   : {100 * nb_avec_citation / nb_factuelles:.1f} %  ({nb_avec_citation}/{nb_factuelles})")
        print(f"Citations invalides (numéro inexistant): {nb_citations_invalides}")
    if nb_doc:
        print(f"Questions doc citant le bon article    : {100 * nb_bon_article_cite / nb_doc:.1f} %  ({nb_bon_article_cite}/{nb_doc})")

    # --- Pré-notation (on calcule tout avant d'écrire, pour ne jamais laisser un fichier à moitié)
    a_verifier = 0
    lignes_sortie = []
    for ligne in lignes:
        cas = cas_par_id[ligne["id"]]
        note, raison = pre_noter(cas, ligne, films)
        a_verifier += note is None
        lignes_sortie.append([niveau, ligne["id"], cas["type"], "" if note is None else note,
                              f"[auto] {raison}", cas["question"], cas["reponse_attendue"], ligne["reponse"]])

    with open(fichier_a_valider, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["niveau", "id", "type", "correct", "commentaire", "question", "reponse_attendue", "reponse"])
        writer.writerows(lignes_sortie)

    print(f"\nPré-notation écrite dans {fichier_a_valider} : {a_verifier} cas à vérifier à la main.")
    print("Relis le fichier, complète la colonne 'correct' (1 ou 0), puis lance :")
    print(f"  uv run eval/analyse_niveau.py {niveau} --valider")


def valider(fichier_a_valider):
    """Copie les notes relues dans eval/jugements.csv (sans écraser les notes déjà présentes)."""
    with open(fichier_a_valider, encoding="utf-8-sig", newline="") as f:
        notes = list(csv.DictReader(f))
    manquantes = [n["id"] for n in notes if n["correct"] not in ("0", "1")]
    if manquantes:
        print(f"Notes manquantes ou invalides pour : {manquantes}")
        print("Complète la colonne 'correct' avec 0 ou 1, puis relance.")
        return

    with open(JUGEMENTS, encoding="utf-8-sig", newline="") as f:
        deja = {(l["niveau"], l["id"]) for l in csv.DictReader(f)}

    # Si le fichier ne finit pas par un retour à la ligne, on en ajoute un
    contenu = JUGEMENTS.read_bytes()
    if contenu and not contenu.endswith(b"\n"):
        with open(JUGEMENTS, "ab") as f:
            f.write(b"\n")

    ajoutees = 0
    with open(JUGEMENTS, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for n in notes:
            if (n["niveau"], n["id"]) in deja:
                continue
            commentaire = n["commentaire"].replace("[auto] ", "")
            writer.writerow([n["niveau"], n["id"], n["correct"], commentaire])
            ajoutees += 1
    print(f"{ajoutees} jugements ajoutés à {JUGEMENTS}. Lance maintenant : uv run eval/metrics.py")


if __name__ == "__main__":
    main()