"""Détection assistée de contenus potentiellement abusifs (chap. 5.5 et 6.5).

Approche hybride :
1. Lexique pondéré FR/wolof -> score explicable (quels termes, quelles catégories).
2. Classifieur TF-IDF sur n-grammes de caractères + régression logistique.
   Les n-grammes de caractères résistent aux variations d'orthographe du wolof
   écrit (« dof », « doff », « dofff ») et au mélange français-wolof.
3. Score final = moyenne des deux, relevé au poids du lexique quand une
   catégorie critique (menace, chantage, incitation) est repérée.

La détection est une AIDE à la décision : elle priorise les dossiers pour
l'acteur habilité, elle ne décide jamais seule. Elle ne s'applique qu'aux
contenus que la victime ou le déclarant choisit de transmettre (aucune
surveillance des conversations).
"""
import os
import re
import unicodedata

from .lexique import CATEGORIES_CRITIQUES, LEXIQUE

SEUIL_ABUSIF = 0.6
SEUIL_A_VERIFIER = 0.35

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "@": "a", "$": "s"})


def normaliser(texte: str) -> str:
    texte = (texte or "").lower().translate(_LEET)
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))  # é->e, ë->e, ñ->n
    texte = re.sub(r"[^a-z\s]", " ", texte)  # ponctuation, apostrophes, emojis
    texte = re.sub(r"(.)\1{2,}", r"\1\1", texte)  # « nuuuul » -> « nuul »
    return re.sub(r"\s+", " ", texte).strip()


def _compiler():
    entrees = []
    for categorie, langues in LEXIQUE.items():
        for langue, termes in langues.items():
            for terme, poids in termes:
                motif = re.compile(r"(?<![a-z])" + re.escape(terme) + r"(?![a-z])")
                entrees.append((motif, terme, poids, categorie, langue))
    return entrees


_ENTREES = _compiler()


def analyse_lexicale(texte: str) -> dict:
    norm = normaliser(texte)
    trouves = []
    for motif, terme, poids, categorie, langue in _ENTREES:
        if motif.search(norm):
            trouves.append({"terme": terme, "poids": poids, "categorie": categorie, "langue": langue})
    # Combinaison « probabiliste » : 1 - produit des (1 - poids)
    reste = 1.0
    for t in trouves:
        reste *= 1 - t["poids"]
    score = round(1 - reste, 3) if trouves else 0.0
    categories = sorted({t["categorie"] for t in trouves})
    poids_critique = max((t["poids"] for t in trouves if t["categorie"] in CATEGORIES_CRITIQUES), default=0.0)
    return {"score": score, "termes": trouves, "categories": categories, "poids_critique": poids_critique}


class Detecteur:
    def __init__(self, chemin_modele=None):
        self.modele = None
        self.chemin_modele = chemin_modele
        if chemin_modele and os.path.exists(chemin_modele):
            import joblib

            self.modele = joblib.load(chemin_modele)

    @property
    def modele_disponible(self):
        return self.modele is not None

    def proba_modele(self, texte):
        if not self.modele:
            return None
        return float(self.modele.predict_proba([normaliser(texte)])[0][1])

    def analyser(self, texte: str) -> dict:
        lex = analyse_lexicale(texte)
        p_modele = self.proba_modele(texte)
        if p_modele is None:
            score = lex["score"]
            methode = "lexique"
        else:
            score = 0.5 * p_modele + 0.5 * lex["score"]
            methode = "hybride"
        score = max(score, lex["poids_critique"])
        score = round(min(score, 1.0), 3)

        if score >= SEUIL_ABUSIF:
            niveau, libelle = "abusif", "Contenu probablement abusif"
        elif score >= SEUIL_A_VERIFIER:
            niveau, libelle = "a_verifier", "À vérifier par un humain"
        else:
            niveau, libelle = "aucun", "Pas d'indice détecté"

        return {
            "score": score,
            "niveau": niveau,
            "libelle": libelle,
            "methode": methode,
            "score_lexique": lex["score"],
            "score_modele": None if p_modele is None else round(p_modele, 3),
            "categories": lex["categories"],
            "critique": bool(set(lex["categories"]) & CATEGORIES_CRITIQUES),
            "termes": [t["terme"] for t in lex["termes"]],
            "langues": sorted({t["langue"] for t in lex["termes"]}),
        }


_instance = None


def get_detecteur(app=None):
    """Instance unique, rechargée si le modèle est réentraîné."""
    global _instance
    from flask import current_app

    app = app or current_app
    chemin = app.config["MODEL_PATH"]
    if _instance is None or _instance.chemin_modele != chemin or (
        not _instance.modele_disponible and os.path.exists(chemin)
    ):
        _instance = Detecteur(chemin)
    return _instance


def reinitialiser():
    global _instance
    _instance = None
