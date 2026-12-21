"""Entraînement et évaluation du classifieur (chap. 6.5 du mémoire).

- ``entrainer(corpus, sortie)`` : entraîne sur tout le corpus et sauvegarde le modèle.
- ``evaluer(corpus, rapport)`` : protocole d'évaluation reproductible :
    * découpage stratifié 75 % / 25 % (graine fixe) ;
    * comparaison lexique seul / modèle seul / hybride sur le jeu de test ;
    * validation croisée stratifiée à 5 plis du modèle ;
    * résultats par langue et liste des erreurs, écrits en Markdown.
"""
import csv
import os
from datetime import datetime

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

from .detecteur import SEUIL_ABUSIF, Detecteur, analyse_lexicale, normaliser

GRAINE = 42
CORPUS_DEFAUT = os.path.join(os.path.dirname(__file__), "data", "corpus_demo.csv")


def charger_corpus(chemin=CORPUS_DEFAUT):
    with open(chemin, encoding="utf-8") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    return lignes


def construire_pipeline():
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=1)),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=2000, C=4.0)),
        ]
    )


def entrainer(chemin_corpus=CORPUS_DEFAUT, sortie=None):
    import joblib

    lignes = charger_corpus(chemin_corpus)
    X = [normaliser(l["texte"]) for l in lignes]
    y = [int(l["label"]) for l in lignes]
    pipe = construire_pipeline().fit(X, y)
    if sortie:
        os.makedirs(os.path.dirname(sortie), exist_ok=True)
        joblib.dump(pipe, sortie)
    return pipe, len(lignes)


def _metriques(y_vrai, y_pred):
    return {
        "exactitude": accuracy_score(y_vrai, y_pred),
        "precision": precision_score(y_vrai, y_pred, zero_division=0),
        "rappel": recall_score(y_vrai, y_pred, zero_division=0),
        "f1": f1_score(y_vrai, y_pred, zero_division=0),
        "matrice": confusion_matrix(y_vrai, y_pred, labels=[0, 1]).tolist(),
    }


def evaluer(chemin_corpus=CORPUS_DEFAUT, rapport=None):
    lignes = charger_corpus(chemin_corpus)
    y = np.array([int(l["label"]) for l in lignes])
    idx_train, idx_test = train_test_split(np.arange(len(lignes)), test_size=0.25, stratify=y, random_state=GRAINE)

    pipe = construire_pipeline().fit([normaliser(lignes[i]["texte"]) for i in idx_train], y[idx_train])
    det = Detecteur()
    det.modele = pipe

    test = [lignes[i] for i in idx_test]
    y_test = y[idx_test]
    pred_lex, pred_mod, pred_hyb, erreurs = [], [], [], []
    for l, vrai in zip(test, y_test):
        lex = analyse_lexicale(l["texte"])["score"]
        mod = det.proba_modele(l["texte"])
        hyb = det.analyser(l["texte"])["score"]
        pred_lex.append(int(lex >= SEUIL_ABUSIF))
        pred_mod.append(int(mod >= 0.5))
        p = int(hyb >= SEUIL_ABUSIF)
        pred_hyb.append(p)
        if p != vrai:
            erreurs.append((l, vrai, p, hyb))

    resultats = {
        "Lexique seul": _metriques(y_test, pred_lex),
        "Modèle TF-IDF + régression logistique": _metriques(y_test, pred_mod),
        "Hybride (retenu)": _metriques(y_test, pred_hyb),
    }

    cv = cross_val_score(
        construire_pipeline(),
        [normaliser(l["texte"]) for l in lignes],
        y,
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=GRAINE),
        scoring="f1",
    )

    par_langue = {}
    for langue in ("fr", "wo", "mix"):
        sel = [k for k, l in enumerate(test) if l["langue"] == langue]
        if sel:
            par_langue[langue] = (len(sel), f1_score(y_test[sel], np.array(pred_hyb)[sel], zero_division=0))

    md = _rapport_markdown(lignes, idx_train, idx_test, resultats, cv, par_langue, erreurs)
    if rapport:
        os.makedirs(os.path.dirname(rapport), exist_ok=True)
        with open(rapport, "w", encoding="utf-8") as f:
            f.write(md)
    return resultats, cv, md


def _rapport_markdown(lignes, idx_train, idx_test, resultats, cv, par_langue, erreurs):
    n_pos = sum(int(l["label"]) for l in lignes)
    langues = {}
    for l in lignes:
        langues[l["langue"]] = langues.get(l["langue"], 0) + 1
    out = [
        "# Évaluation du mécanisme de détection assistée",
        "",
        f"_Généré le {datetime.now():%d/%m/%Y à %H:%M}_",
        "",
        "## 1. Jeu de données",
        "",
        f"- Taille : **{len(lignes)} messages** ({n_pos} abusifs, {len(lignes) - n_pos} non abusifs)",
        "- Répartition par langue : " + ", ".join(f"{k} = {v}" for k, v in sorted(langues.items())),
        "- Le corpus contient des **pièges** (faux positifs probables : « je vais te tuer à FIFA », « envoie-moi la photo du tableau »).",
        "- Corpus de **démonstration** rédigé pour le prototype : à remplacer par un corpus réel, anonymisé et annoté par plusieurs annotateurs.",
        "",
        "## 2. Méthode",
        "",
        f"- Découpage stratifié : {len(idx_train)} messages d'entraînement / {len(idx_test)} de test (graine {GRAINE}).",
        "- Prétraitement : minuscules, suppression des accents (ë→e, ñ→n), ponctuation et émojis retirés, lettres répétées réduites.",
        "- Modèle : TF-IDF sur n-grammes de caractères (2 à 5) + régression logistique pondérée.",
        f"- Hybride : moyenne (modèle, lexique), relevée au poids lexical si une catégorie critique est détectée. Seuil « abusif » = {SEUIL_ABUSIF}.",
        "",
        "## 3. Résultats sur le jeu de test",
        "",
        "| Méthode | Exactitude | Précision | Rappel | F1 |",
        "|---|---|---|---|---|",
    ]
    for nom, m in resultats.items():
        out.append(f"| {nom} | {m['exactitude']:.2f} | {m['precision']:.2f} | {m['rappel']:.2f} | {m['f1']:.2f} |")
    m = resultats["Hybride (retenu)"]["matrice"]
    out += [
        "",
        "Matrice de confusion (hybride) :",
        "",
        "| | Prédit non abusif | Prédit abusif |",
        "|---|---|---|",
        f"| **Réel non abusif** | {m[0][0]} (VN) | {m[0][1]} (FP) |",
        f"| **Réel abusif** | {m[1][0]} (FN) | {m[1][1]} (VP) |",
        "",
        f"Validation croisée à 5 plis (modèle seul) : F1 moyen = **{cv.mean():.2f}** (écart-type {cv.std():.2f}).",
        "",
        "F1 de l'hybride par langue sur le jeu de test :",
        "",
    ]
    for langue, (n, f1) in par_langue.items():
        out.append(f"- {langue} : F1 = {f1:.2f} ({n} messages)")
    out += ["", "## 4. Erreurs (hybride)", ""]
    if not erreurs:
        out.append("Aucune erreur sur ce jeu de test.")
    else:
        out += ["| Message | Réel | Prédit | Score |", "|---|---|---|---|"]
        for l, vrai, pred, score in erreurs:
            out.append(f"| {l['texte']} | {vrai} | {pred} | {score:.2f} |")
    out += [
        "",
        "## 5. Limites",
        "",
        "- Corpus réduit et rédigé pour la démonstration : les scores sont indicatifs et surestiment probablement la performance réelle.",
        "- Le wolof écrit n'a pas d'orthographe stabilisée chez les jeunes : le lexique doit être enrichi avec des locuteurs.",
        "- Le contexte (ironie, relation entre les personnes, répétition dans le temps) reste mal capté : la décision finale revient à un humain.",
        "",
    ]
    return "\n".join(out)
