"""Outils de l'agent (N2).

4 outils, chacun = une fonction Python + sa description pour le LLM (format "tools" de Groq) :
1. rechercher_documents   : cherche dans le corpus Wikipédia (recherche hybride du N1)
2. chercher_film          : infos d'un film (date de sortie, durée) dans films.json
3. calculer_duree_totale  : additionne les durées de plusieurs films (calcul exact, pas par le LLM)
4. programme_visionnage   : construit un programme qui respecte une durée maximale
5. sauvegarder_watchlist  : action IRRÉVERSIBLE -> exige la confirmation de l'utilisateur
"""
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

FILMS = json.loads(Path("data/raw/films.json").read_text(encoding="utf-8"))["films"]
DATE_DOOMSDAY = "2026-12-14"          # sortie d'Avengers: Doomsday (données Wikidata)
DOSSIER_WATCHLISTS = Path("data/watchlists")

_recherche = None


def obtenir_recherche():
    """La recherche hybride du N1, chargée une seule fois (c'est long)."""
    global _recherche
    if _recherche is None:
        from rag_marvel_companion.recherche import Recherche
        _recherche = Recherche()
    return _recherche


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", (texte or "").lower().replace("’", "'"))
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texte).strip()


def trouver_film(titre):
    """Le film de films.json qui correspond le mieux au titre donné (ou None)."""
    cherche = normaliser(titre)
    if not cherche:
        return None
    for film in FILMS:                                  # 1. titre exact
        if normaliser(film["titre"]) == cherche:
            return film
    candidats = [f for f in FILMS if cherche in normaliser(f["titre"])]   # 2. titre contenu
    if not candidats:
        candidats = [f for f in FILMS if normaliser(f["titre"]) in cherche]
    if len(candidats) == 1:
        return candidats[0]
    return None


# ---------------------------------------------------------------- les outils

def chercher_film(titre):
    film = trouver_film(titre)
    if film is None:
        proches = [f["titre"] for f in FILMS if any(m in normaliser(f["titre"]) for m in normaliser(titre).split())]
        return {"erreur": f"Film introuvable ou ambigu : {titre}", "films_proches": proches[:8]}
    return {"titre": film["titre"], "date_sortie": film["date_sortie"], "duree_min": film["duree_min"]}


def calculer_duree_totale(titres):
    details, introuvables = [], []
    for titre in titres:
        film = trouver_film(titre)
        if film is None or film["duree_min"] is None:
            introuvables.append(titre)
        else:
            details.append({"titre": film["titre"], "duree_min": film["duree_min"]})
    total = sum(d["duree_min"] for d in details)
    return {"films": details, "total_min": total, "total_heures": f"{total // 60} h {total % 60:02d}",
            "introuvables": introuvables}


def programme_visionnage(duree_max_min, dernier_film_vu=None):
    """Films sortis après dernier_film_vu et avant Doomsday, dans l'ordre de sortie,
    sans dépasser duree_max_min (on saute un film s'il ne rentre plus)."""
    date_depart = "0000"
    if dernier_film_vu:
        film_vu = trouver_film(dernier_film_vu)
        if film_vu is None:
            return {"erreur": f"Film introuvable ou ambigu : {dernier_film_vu}"}
        date_depart = film_vu["date_sortie"]

    disponibles = [f for f in FILMS
                   if f["duree_min"] and date_depart < f["date_sortie"] < DATE_DOOMSDAY]
    programme, total = [], 0
    for film in disponibles:                        # films.json est déjà trié par date
        if total + film["duree_min"] <= duree_max_min:
            programme.append({"titre": film["titre"], "date_sortie": film["date_sortie"],
                              "duree_min": film["duree_min"]})
            total += film["duree_min"]
    non_retenus = [f["titre"] for f in disponibles if f["titre"] not in {p["titre"] for p in programme}]
    return {"programme": programme, "total_min": total, "limite_min": duree_max_min,
            "films_non_retenus_faute_de_temps": non_retenus}


def sauvegarder_watchlist(titres, confirme_par_utilisateur=False):
    """Action irréversible : n'écrit le fichier que si l'utilisateur a confirmé."""
    if not confirme_par_utilisateur:
        return {"statut": "CONFIRMATION_REQUISE",
                "message": "Action irréversible : demande à l'utilisateur de confirmer avant de sauvegarder."}
    DOSSIER_WATCHLISTS.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER_WATCHLISTS / f"watchlist_{datetime.now():%Y%m%d_%H%M%S}.json"
    chemin.write_text(json.dumps({"films": titres}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"statut": "SAUVEGARDEE", "fichier": str(chemin)}


# ---------------------------------------------------------------- descriptions pour le LLM

DESCRIPTIONS = [
    {"type": "function", "function": {
        "name": "rechercher_documents",
        "description": "Cherche des passages dans le corpus Wikipédia (anglais) sur le MCU : intrigues, "
                       "personnages, séries, événements. Renvoie des passages numérotés à citer avec [n].",
        "parameters": {"type": "object", "properties": {
            "requete": {"type": "string", "description": "La question ou des mots-clés (de préférence en anglais)."}},
            "required": ["requete"]}}},
    {"type": "function", "function": {
        "name": "chercher_film",
        "description": "Donne la date de sortie et la durée (minutes) d'un film du MCU.",
        "parameters": {"type": "object", "properties": {
            "titre": {"type": "string", "description": "Titre anglais du film, ex. 'Iron Man 2'."}},
            "required": ["titre"]}}},
    {"type": "function", "function": {
        "name": "calculer_duree_totale",
        "description": "Additionne exactement les durées de plusieurs films du MCU.",
        "parameters": {"type": "object", "properties": {
            "titres": {"type": "array", "items": {"type": "string"}, "description": "Titres anglais des films."}},
            "required": ["titres"]}}},
    {"type": "function", "function": {
        "name": "programme_visionnage",
        "description": "Construit un programme de films du MCU à voir avant Avengers: Doomsday, dans l'ordre "
                       "de sortie, sans dépasser une durée maximale.",
        "parameters": {"type": "object", "properties": {
            "duree_max_min": {"type": "integer", "description": "Temps disponible en minutes (10 h = 600)."},
            "dernier_film_vu": {"type": "string",
                                "description": "Titre anglais du dernier film déjà vu (omettre si aucun)."}},
            "required": ["duree_max_min"]}}},
    {"type": "function", "function": {
        "name": "sauvegarder_watchlist",
        "description": "Sauvegarde une liste de films dans un fichier. ACTION IRRÉVERSIBLE : ne mettre "
                       "confirme_par_utilisateur=true que si l'utilisateur a explicitement dit oui.",
        "parameters": {"type": "object", "properties": {
            "titres": {"type": "array", "items": {"type": "string"}},
            "confirme_par_utilisateur": {"type": "boolean"}},
            "required": ["titres", "confirme_par_utilisateur"]}}},
]


def executer_outil(nom, arguments, passages_vus):
    """Lance l'outil demandé par le LLM. passages_vus garde tous les passages retrouvés,
    numérotés de 1 à n sur toute la conversation (pour les citations)."""
    if nom == "rechercher_documents":
        passages = obtenir_recherche().rechercher(arguments.get("requete", ""), k=5,
                                                  question_en=arguments.get("requete", ""))
        sortie = []
        for p in passages:
            passages_vus.append(p)
            sortie.append({"numero": len(passages_vus), "source": f"{p['titre']} — {p['section']}",
                           "texte": p["texte"]})
        return sortie
    if nom == "chercher_film":
        return chercher_film(arguments.get("titre", ""))
    if nom == "calculer_duree_totale":
        return calculer_duree_totale(arguments.get("titres", []))
    if nom == "programme_visionnage":
        return programme_visionnage(int(arguments.get("duree_max_min", 0)), arguments.get("dernier_film_vu"))
    if nom == "sauvegarder_watchlist":
        return sauvegarder_watchlist(arguments.get("titres", []), bool(arguments.get("confirme_par_utilisateur")))
    return {"erreur": f"Outil inconnu : {nom}"}
