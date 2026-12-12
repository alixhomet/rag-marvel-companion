"""Récupère les articles Wikipédia (version au 1er décembre 2026) -> data/raw/docs.json"""
import json
import time
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup

API_WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "MarvelCompanion/0.1 (projet ECE)"
DATE_GEL = "2026-12-01T00:00:00Z"   # on prend la version des articles à cette date

# Sections à ignorer (plus de texte utile après)
SECTIONS_STOP = {"References", "See also", "External links", "Notes", "Further reading"}


def appeler_api(params):
    """Appelle l'API Wikipédia, avec 5 essais si la connexion coupe."""
    for essai in range(1, 9):
        try:
            response = requests.get(
                API_WIKIPEDIA,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=60,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as erreur:
            attente = 5 * essai
            print(f"   connexion ratée (essai {essai}/5) : nouvel essai dans {attente} s")
            time.sleep(attente)
    raise RuntimeError("L'API Wikipédia ne répond pas après 8 essais")


def trouver_revid(titre):
    """Renvoie (titre_officiel, revid, date) de la version au 1er décembre, ou None si introuvable."""
    donnees = appeler_api({
        "action": "query",
        "prop": "revisions",
        "titles": titre,
        "redirects": 1,            # suit les redirections (ex : "Doctor Doom" -> vrai article)
        "rvlimit": 1,              # une seule version...
        "rvstart": DATE_GEL,       # ...en partant du 1er décembre...
        "rvdir": "older",          # ...et en remontant dans le passé
        "rvprop": "ids|timestamp",
        "format": "json",
        "formatversion": 2,
    })
    page = donnees["query"]["pages"][0]

    # Article qui n'existe pas, ou pas encore créé au 1er décembre
    if "revisions" not in page:
        return None

    revision = page["revisions"][0]
    return page["title"], revision["revid"], revision["timestamp"]


def extraire_sections(revid):
    """Récupère une version d'un article et la découpe en sections."""
    donnees = appeler_api({
        "action": "parse",
        "oldid": revid,
        "prop": "text",
        "format": "json",
        "formatversion": 2,
    })
    html = donnees["parse"]["text"]  # la page HTML complète, avec les balises <p>, <h2>...
    soup = BeautifulSoup(html, "html.parser")

    # Supprime les notes [a], [12]...
    for note in soup.find_all("sup", class_="reference"):
        note.decompose()

    # Découpe en sections
    sections = []                       # [{"section": ..., "texte": ...}, ...]
    section_en_cours = "Introduction"   # avant le premier titre, on est dans l'intro

    for element in soup.find_all(["h2", "h3", "p"]):
        if element.name in ("h2", "h3"):          # c'est un titre
            section_en_cours = element.text.strip()
            if section_en_cours in SECTIONS_STOP:
                break
        else:                                     # c'est un paragraphe
            texte = element.text.strip()
            if texte:
                sections.append({"section": section_en_cours, "texte": texte})

    return sections


def lire_titres():
    """Liste des articles à récupérer : les films + data/pages.txt (s'il existe)."""
    films = json.loads(Path("data/raw/films.json").read_text(encoding="utf-8"))["films"]
    titres = [film["wikipedia"] for film in films if film["wikipedia"]]

    fichier_pages = Path("data/pages.txt")
    if fichier_pages.exists():
        for ligne in fichier_pages.read_text(encoding="utf-8").splitlines():
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#"):   # ignore lignes vides et commentaires
                titres.append(ligne)

    return titres


# ---------------- Programme principal ----------------

titres = lire_titres()
print(f"{len(titres)} articles à récupérer\n")

documents = []
introuvables = []
deja_vus = set()   # pour ne pas prendre 2 fois le même article (2 titres -> même page)

for numero, titre in enumerate(titres, start=1):
    print(f"[{numero}/{len(titres)}] {titre}")

    infos = trouver_revid(titre)
    if infos is None:
        print("   introuvable")
        introuvables.append(titre)
        continue

    titre_officiel, revid, date_version = infos
    if titre_officiel in deja_vus:
        print("   déjà récupéré, on passe")
        continue
    deja_vus.add(titre_officiel)

    sections = extraire_sections(revid)
    documents.append({
        "titre": titre_officiel,
        "revid": revid,
        "date_version": date_version,
        "url": f"https://en.wikipedia.org/w/index.php?oldid={revid}",
        "sections": sections,
    })
    print(f"   {len(sections)} paragraphes (version du {date_version[:10]})")

    time.sleep(0.5)   # on laisse respirer l'API de Wikipédia

# Sauvegarde
resultat = {
    "source": "Wikipédia en anglais (https://en.wikipedia.org)",
    "licence": "CC BY-SA 4.0",
    "date_gel": DATE_GEL[:10],
    "recupere_le": date.today().isoformat(),
    "introuvables": introuvables,
    "documents": documents,
}
Path("data/raw").mkdir(parents=True, exist_ok=True)
Path("data/raw/docs.json").write_text(
    json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"\n{len(documents)} articles sauvegardés dans data/raw/docs.json")
if introuvables:
    print("Introuvables (à corriger dans data/pages.txt) :", introuvables)