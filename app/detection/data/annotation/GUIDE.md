# Guide d'annotation du corpus (français, wolof, mélange)

But : élargir le corpus de détection avec des messages **validés par des locuteurs**.
Les scores ne sont crédibles que si les annotations viennent réellement de ces personnes.

## Qui annote
Deux personnes parlant le wolof et le français, chacune **seule**, sans voir les réponses de l'autre.

## Règles
- Aucun message réel permettant d'identifier une personne : pas de nom, numéro, pseudonyme, école.
- Aucun message recueilli auprès d'un mineur sans les autorisations nécessaires.
- Écrire le wolof comme les jeunes l'écrivent : les variantes d'orthographe sont utiles.
- Prévoir autant de messages non abusifs que de messages abusifs, dont des pièges
  (ironie amicale, mot violent dans un contexte anodin).

## Préparation
Une personne prépare la liste des messages. Chaque annotateur reçoit une copie de
`modele_annotation.csv` avec les mêmes messages, dans la colonne `texte`.

| Colonne | Valeurs |
|---|---|
| texte | le message (sans point-virgule, ou entre guillemets) |
| label | `1` abusif, `0` non abusif |
| langue | `fr`, `wo`, `mix` |
| categorie | `insulte`, `menace`, `humiliation`, `chantage`, `exclusion`, `rumeurs`, `usurpation`, `incitation`, `neutre`, `neutre_piege` |

Le fichier est enregistré en CSV, séparateur `;`, encodage UTF-8.

## Fusion
Depuis le dossier du projet :

    python -m app.detection.annotation annotateur1.csv annotateur2.csv -o corpus_elargi.csv

Seuls les messages sur lesquels les deux personnes s'accordent (`label` et `langue`) sont
ajoutés. Les désaccords sont écrits dans `corpus_elargi_desaccords.csv`, à discuter.
L'accord entre annotateurs (kappa de Cohen) est affiché : à citer avec les résultats.

## Évaluation et entraînement

    flask --app run evaluate --corpus corpus_elargi.csv
    flask --app run train --corpus corpus_elargi.csv

`evaluate` remplace `docs/evaluation_detection.md`. Le jeu de test change avec le corpus :
les nouveaux scores ne se comparent pas directement à ceux obtenus sur 157 messages.
