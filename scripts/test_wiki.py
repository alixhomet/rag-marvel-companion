import requests
from bs4 import BeautifulSoup

# Sections à ignorer (plus de texte utile après)
SECTIONS_STOP = {"References", "See also", "External links", "Notes", "Further reading"}

response = requests.get(
    "https://en.wikipedia.org/w/api.php",
    params={
        "action": "parse",
        "oldid": 1387857375, #Iron Man
        "prop": "text",
        "format": "json",
        "formatversion": 2,
    },
    headers={"User-Agent": "MarvelCompanion/0.1 (projet ECE)"},
    timeout=60,
)
response.raise_for_status()

# Récupère le HTML
resultat = response.json()
html = resultat["parse"]["text"] # La page HTML complète de l'article, avec les balises <p>, <h2> ...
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
            break                             # on arrête tout
    else:                                     # c'est un paragraphe
        texte = element.text.strip()
        if texte:                             # on ignore les paragraphes vides
            sections.append({"section": section_en_cours, "texte": texte})

# Vérification
print(len(sections), "paragraphes gardés")
for s in sections[:10]:
    print(f"[{s['section']}] {s['texte'][:60]}")