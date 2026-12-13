"""BM25 :

Pour une requête Q et un chunk C, le score BM25 est la somme, sur chaque mot q de Q :

    idf(q) * tf(q, C) * (k1 + 1) / (tf(q, C) + k1 * (1 - b + b * longueur(C) / longueur_moyenne))

    idf(q) = log(1 + (N - df(q) + 0.5) / (df(q) + 0.5))

- tf(q, C)  : nombre de fois où le mot q apparaît dans le chunk C
- df(q)     : nombre de chunks qui contiennent q
- N         : nombre total de chunks
- k1 = 1.5  : à quel point répéter un mot augmente le score (l'effet plafonne vite)
- b  = 0.75 : à quel point on pénalise les chunks longs

"""
import math
import re
from collections import Counter

# Mots trop fréquents pour aider à chercher (le corpus est en anglais)
MOTS_VIDES = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from",
    "had", "has", "have", "he", "her", "his", "in", "into", "is", "it", "its", "of",
    "on", "or", "she", "that", "the", "their", "they", "this", "to", "was", "were",
    "which", "who", "with", "what", "when", "where", "how",
    # quelques mots français, au cas où une question n'est pas traduite
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "est", "qui", "que",
}


def tokeniser(texte):
    """Texte -> liste de mots propres : minuscules, sans ponctuation, sans mots vides."""
    minuscule = texte.lower()                                   # 1. minuscules
    sans_ponctuation = re.sub(r"[^\w\s]", " ", minuscule)       # 2. ponctuation -> espace
    tokens = sans_ponctuation.split()                           #    découpe en mots
    return [t for t in tokens if t not in MOTS_VIDES]           # 3. enlève les mots vides


def texte_a_indexer(chunk):
    """Ce que BM25 lit pour un chunk : titre + section + texte.

    On ajoute le titre car un passage de l'article "Doctor Doom" ne répète pas
    forcément le mot "Doom" ; avec le titre, il est retrouvé quand même.
    """
    return f"{chunk['titre']} {chunk['section']} {chunk['texte']}"


def score_du_resultat(resultat):
    """Sert à trier les résultats (numéro, score) par score."""
    return resultat[1]


class BM25:
    def __init__(self, textes, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b

        # --- Compter ---
        self.tf = []                # pour chaque chunk : Counter {mot: nb d'apparitions}
        self.longueurs = []         # pour chaque chunk : nombre de mots
        self.df = Counter()         # pour chaque mot : nombre de chunks qui le contiennent

        for texte in textes:
            tokens = tokeniser(texte)
            compte = Counter(tokens)
            self.tf.append(compte)
            self.longueurs.append(len(tokens))
            for mot in compte:      # chaque mot DIFFÉRENT du chunk compte 1 fois
                self.df[mot] += 1

        self.nb_chunks = len(textes)
        self.longueur_moyenne = sum(self.longueurs) / self.nb_chunks

        # --- IDF : plus un mot est rare, plus il compte ---
        self.idf = {}
        for mot, df in self.df.items():
            self.idf[mot] = math.log(1 + (self.nb_chunks - df + 0.5) / (df + 0.5))

    def score(self, tokens_requete, numero):
        """--- Score BM25 d'un chunk pour une requête déjà tokenisée ---"""
        compte = self.tf[numero]
        normalisation = 1 - self.b + self.b * self.longueurs[numero] / self.longueur_moyenne
        total = 0.0
        for mot in tokens_requete:
            if mot not in compte:
                continue
            tf = compte[mot]
            total += self.idf[mot] * tf * (self.k1 + 1) / (tf + self.k1 * normalisation)
        return total

    def rechercher(self, requete, k=5):
        """Les k meilleurs chunks : liste de (numéro du chunk, score), du meilleur au moins bon."""
        tokens_requete = set(tokeniser(requete))   # set : un mot répété dans la question compte 1 fois
        resultats = []
        for numero in range(self.nb_chunks):
            s = self.score(tokens_requete, numero)
            if s > 0:
                resultats.append((numero, s))
        resultats.sort(key=score_du_resultat, reverse=True)
        return resultats[:k]


if __name__ == "__main__":
    from rag_marvel_companion.chunking import charger_chunks

    chunks = charger_chunks()
    bm25 = BM25([texte_a_indexer(c) for c in chunks])

    # Vérifications de l'index
    print(f"{bm25.nb_chunks} chunks indexés, longueur moyenne {bm25.longueur_moyenne:.0f} mots")
    for mot in ["doom", "film", "tesseract"]:
        print(f"  '{mot}' : dans {bm25.df[mot]} chunks, idf = {bm25.idf[mot]:.2f}")

    # Recherches de test (questions inventées en anglais)
    for question in ["Doctor Doom Fantastic Four", "Thanos snap half of all life", "Tesseract Loki"]:
        print(f"\nQ : {question}")
        for numero, score in bm25.rechercher(question, k=3):
            c = chunks[numero]
            print(f"  {score:5.1f}  {c['titre']} — {c['section']}")