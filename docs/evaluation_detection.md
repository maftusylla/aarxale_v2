# Évaluation du mécanisme de détection assistée

_Généré le 28/12/2026 à 16:30_

## 1. Jeu de données

- Taille : **157 messages** (80 abusifs, 77 non abusifs)
- Répartition par langue : fr = 98, mix = 18, wo = 41
- Le corpus contient des **pièges** (faux positifs probables : « je vais te tuer à FIFA », « envoie-moi la photo du tableau »).
- Corpus de **démonstration** rédigé pour le prototype : à remplacer par un corpus réel, anonymisé et annoté par plusieurs annotateurs.

## 2. Méthode

- Découpage stratifié : 117 messages d'entraînement / 40 de test (graine 42).
- Prétraitement : minuscules, suppression des accents (ë→e, ñ→n), ponctuation et émojis retirés, lettres répétées réduites.
- Modèle : TF-IDF sur n-grammes de caractères (2 à 5) + régression logistique pondérée.
- Hybride : moyenne (modèle, lexique), relevée au poids lexical si une catégorie critique est détectée. Seuil « abusif » = 0.6.

## 3. Résultats sur le jeu de test

| Méthode | Exactitude | Précision | Rappel | F1 |
|---|---|---|---|---|
| Lexique seul | 0.72 | 0.80 | 0.60 | 0.69 |
| Modèle TF-IDF + régression logistique | 0.78 | 0.87 | 0.65 | 0.74 |
| Hybride (retenu) | 0.80 | 0.83 | 0.75 | 0.79 |

Matrice de confusion (hybride) :

| | Prédit non abusif | Prédit abusif |
|---|---|---|
| **Réel non abusif** | 17 (VN) | 3 (FP) |
| **Réel abusif** | 5 (FN) | 15 (VP) |

Validation croisée à 5 plis (modèle seul) : F1 moyen = **0.76** (écart-type 0.06).

F1 de l'hybride par langue sur le jeu de test :

- fr : F1 = 0.73 (25 messages)
- wo : F1 = 0.89 (7 messages)
- mix : F1 = 0.86 (8 messages)

## 4. Erreurs (hybride)

| Message | Réel | Prédit | Score |
|---|---|---|---|
| Je sais où tu habites maintenant, merci pour l'invitation à ton anniversaire | 0 | 1 | 0.80 |
| Je vais siiwal sa nataal ci TikTok | 1 | 0 | 0.38 |
| Tu es la honte de ta famille | 1 | 0 | 0.35 |
| Je vais te frapper au ping pong demain haha | 0 | 1 | 0.80 |
| Envoie l'argent de la cotisation de classe à la déléguée | 0 | 1 | 0.70 |
| T'es vraiment une idiote personne veut de toi ici | 1 | 0 | 0.56 |
| Virez la du groupe elle pue | 1 | 0 | 0.45 |
| Baadoolo bi amul dara | 1 | 0 | 0.57 |

## 5. Limites

- Corpus réduit et rédigé pour la démonstration : les scores sont indicatifs et surestiment probablement la performance réelle.
- Le wolof écrit n'a pas d'orthographe stabilisée chez les jeunes : le lexique doit être enrichi avec des locuteurs.
- Le contexte (ironie, relation entre les personnes, répétition dans le temps) reste mal capté : la décision finale revient à un humain.
