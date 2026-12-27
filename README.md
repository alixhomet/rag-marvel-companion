# Marvel Companion — Road to *Avengers: Doomsday*

Assistant conversationnel sur le MCU (Marvel Cinematic Universe), construit en **4 niveaux** et évalué avec le **même protocole** à chaque niveau.
Projet du cours d'IA générative (Dr Issam Falih, ECE Paris, DATA&IA APP), parcours **Texte**.
Équipe : Alix Monoury-Homet et Djeumani Siewe Chebeussin.

| Niveau | Ce qui change | Fichier |
|---|---|---|
| **N0** | LLM seul (référence) | `src/rag_marvel_companion/n0.py` |
| **N1** | + RAG : recherche hybride BM25 + dense + RRF, passages numérotés, citations, « Je ne sais pas » | `n1.py`, `recherche.py`, `bm25.py`, `dense.py`, `fusion.py` |
| **N2** | + Agent outillé (5 outils, confirmation avant l'action irréversible) | `n2.py`, `outils.py` |
| **N3** | N1 + reranking par cross-encoder (20 candidats → 5) | `n3.py`, `reranker.py` |

**Composants écrits sans framework** : BM25 (`bm25.py`), fusion RRF (`fusion.py`), boucle d'agent (`n2.py`).

---

## 1. Installation

Prérequis : Python ≥ 3.14 et [uv](https://docs.astral.sh/uv/). Aucun GPU nécessaire.

```bash
git clone https://github.com/alixhomet/rag-marvel-companion.git
cd rag-marvel-companion
uv sync
```

Créer un fichier `.env` à la racine (il est ignoré par Git) :

```
GROQ_API_KEY=votre_clé
```

Clé gratuite sur https://console.groq.com/keys.
LLM utilisé à tous les niveaux : `openai/gpt-oss-20b` via Groq, `temperature=0`, `reasoning_effort="low"` (`llm.py`).

## 2. Données

Le corpus est déjà dans le dépôt (`data/raw/`). Pour le reconstruire :

```bash
uv run scripts/01_fetch_films.py       # Wikidata -> data/raw/films.json (39 films MCU : dates, durées)
uv run scripts/02_fetch_wikipedia.py   # Wikipédia EN -> data/raw/docs.json (106 articles)
```

- Révisions Wikipédia **figées au 1er décembre 2026** (`oldid` enregistré pour chaque article), licence **CC BY-SA 4.0**.
- Wikidata : licence CC0.
- Liste des articles hors films : `data/pages.txt`.

Découpage en chunks (obligatoire une fois, `data/processed/` n'est pas versionné) :

```bash
uv run src/rag_marvel_companion/chunking.py   # -> data/processed/chunks.json (5 310 chunks, ≤ 200 mots)
```

Les embeddings (`intfloat/multilingual-e5-small`) sont calculés automatiquement au premier lancement et mis en cache dans `data/processed/embeddings.npy`.

## 3. Essayer chaque niveau

Discussion en direct (taper `q` pour quitter) :

```bash
uv run src/rag_marvel_companion/chat.py N2   # ou N0, N1, N3
```

Exemples fixes par niveau :

```bash
uv run src/rag_marvel_companion/n0.py
uv run src/rag_marvel_companion/n1.py
uv run src/rag_marvel_companion/n2.py
uv run src/rag_marvel_companion/n3.py
uv run src/rag_marvel_companion/recherche.py   # compare BM25 / dense / hybride (sans LLM)
uv run src/rag_marvel_companion/reranker.py    # compare hybride / hybride + reranker (sans LLM)
```

## 4. Évaluation (recalcule tous les chiffres du rapport)

Jeu de test : `eval/test_set.json` (v1.1, **40 cas figés avant le N1** : 20 doc, 10 multi-étapes, 5 sans réponse, 5 ambigus).

**a. Générer les réponses** (une ligne par essai dans `results/results.csv`, avec la date) :

```bash
uv run eval/eval.py N0
uv run eval/eval.py N1
uv run eval/eval.py N2-1    # 3 essais pour le pass^3
uv run eval/eval.py N2-2
uv run eval/eval.py N2-3
uv run eval/eval.py N3-1
uv run eval/eval.py N3-2
uv run eval/eval.py N3-3
```

Le script reprend là où il s'est arrêté (cas déjà traités ignorés) et attend 60 s en cas de limite d'API.

**b. Noter les réponses** (pré-notation automatique + vérification manuelle) :

```bash
uv run eval/analyse_niveau.py N1            # Recall@5, citations + crée eval/a_valider_N1.csv
#   -> compléter la colonne "correct" (0/1) des cas marqués "à vérifier"
uv run eval/analyse_niveau.py N1 --valider  # ajoute les notes à eval/jugements.csv
```

Nos notes validées sont déjà dans `eval/jugements.csv` (et le détail, avec commentaires, dans `eval/a_valider_*.csv`).

**c. Calculer les métriques** :

```bash
uv run eval/metrics.py          # exactitude par type, abstention, clarification, tokens, latence
uv run eval/analyse_niveau.py N2-1   # Recall@5 et citations d'un niveau
uv run eval/pass3.py N2         # pass^3 (et pass^3 du N3 : uv run eval/pass3.py N3)
uv run eval/comparaison.py      # cas améliorés / dégradés d'un niveau à l'autre
```

## 5. Structure

```
data/raw/            corpus figé (films.json, docs.json)
data/pages.txt       articles Wikipédia ajoutés aux films
scripts/             collecte Wikidata + Wikipédia
src/rag_marvel_companion/
  llm.py             appel Groq (même LLM pour tous les niveaux)
  n0.py n1.py n2.py n3.py
  chunking.py bm25.py dense.py fusion.py recherche.py reranker.py outils.py
eval/                jeu de test, eval.py, notation, métriques
results/results.csv  toutes les réponses, une ligne par (niveau, cas)
```

## 6. Coût

Offre gratuite de Groq : **0 €**. Les tokens consommés par demande sont dans `results/results.csv` et résumés par `eval/metrics.py`.

## 7. Usage des assistants IA

Des assistants IA (Claude, GitHub Copilot) ont été utilisés pour le code et la rédaction ; le détail est dans le rapport, comme le demande le sujet.
