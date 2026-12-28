"""Fusion de deux annotations indépendantes avec le corpus existant (voir data/annotation/GUIDE.md)."""
import argparse
import csv
import os

from sklearn.metrics import cohen_kappa_score

from .detecteur import normaliser
from .entrainement import CORPUS_DEFAUT, charger_corpus

COLONNES = ["texte", "label", "langue", "categorie"]


def _lire(chemin):
    annotations = {}
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        for n, ligne in enumerate(csv.DictReader(f, delimiter=";"), start=2):
            texte = (ligne.get("texte") or "").strip()
            label, langue = (ligne.get("label") or "").strip(), (ligne.get("langue") or "").strip().lower()
            if not texte or label not in ("0", "1") or langue not in ("fr", "wo", "mix"):
                raise ValueError(f"{chemin}, ligne {n} : texte, label (0/1) ou langue (fr/wo/mix) invalide")
            annotations[texte] = {"texte": texte, "label": label, "langue": langue,
                                  "categorie": (ligne.get("categorie") or "").strip()}
    return annotations


def _ecrire(chemin, lignes):
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        sortie = csv.DictWriter(f, fieldnames=COLONNES, delimiter=";", extrasaction="ignore")
        sortie.writeheader()
        sortie.writerows(lignes)


def fusionner(fichier1, fichier2, sortie, corpus=CORPUS_DEFAUT):
    """Écrit le corpus existant complété des messages sur lesquels les deux personnes s'accordent."""
    a, b = _lire(fichier1), _lire(fichier2)
    if set(a) != set(b):
        raise ValueError(f"Les deux fichiers ne contiennent pas les mêmes messages ({len(set(a) ^ set(b))} écart(s)).")
    if os.path.abspath(sortie) == os.path.abspath(corpus):
        raise ValueError("La sortie ne doit pas remplacer le corpus d'origine.")
    base = charger_corpus(corpus)
    connus = {normaliser(l["texte"]) for l in base}
    ajouts, desaccords, doublons = [], [], 0
    for texte, x in a.items():
        y = b[texte]
        if (x["label"], x["langue"]) != (y["label"], y["langue"]):
            desaccords.append(x)
        elif normaliser(texte) in connus:
            doublons += 1
        else:
            connus.add(normaliser(texte))
            ajouts.append(x)
    _ecrire(sortie, base + ajouts)
    _ecrire(os.path.splitext(sortie)[0] + "_desaccords.csv", desaccords)
    kappa = cohen_kappa_score([x["label"] for x in a.values()], [b[t]["label"] for t in a]) if a else None
    return {"ajouts": len(ajouts), "desaccords": len(desaccords), "doublons": doublons, "kappa": kappa}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("annotateur1")
    p.add_argument("annotateur2")
    p.add_argument("-o", "--sortie", default="corpus_elargi.csv")
    args = p.parse_args()
    bilan = fusionner(args.annotateur1, args.annotateur2, args.sortie)
    print(f"Ajoutés : {bilan['ajouts']} · désaccords : {bilan['desaccords']} · doublons : {bilan['doublons']}"
          f" · kappa (label) : {bilan['kappa']:.2f}")
