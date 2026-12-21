# Correspondance entre le prototype et le plan du mémoire

Ce document indique, pour chaque section de la deuxième partie du mémoire, ce que le prototype fournit et où le trouver.

## Chapitre 4 — Analyse des besoins et spécification

| Section | Contenu dans le prototype |
|---|---|
| 4.2 Acteurs | 5 rôles : mineur, parent, établissement, acteur habilité, administrateur (+ déclarant anonyme) — `models.py` (`ROLES`) |
| 4.4 Besoins fonctionnels | Comptes, prévention, signalement, preuves, évaluation de l'urgence, orientation, suivi, gestion des acteurs — voir tableau ci-dessous |
| 4.5 Besoins non fonctionnels | Confidentialité, sécurité, multilinguisme FR/wolof, traçabilité, accessibilité mobile — README § 3 |
| 4.6 Règles de gestion | Voir liste ci-dessous |
| 4.7 Contraintes juridiques | Minimisation (loi 2008-12), consentement du mineur au partage, conservation limitée, preuve intègre |

### Besoins fonctionnels → écrans

| Besoin | Écran / route |
|---|---|
| Gestion des comptes | `/inscription`, `/connexion`, `/admin/utilisateurs` |
| Prévention et sensibilisation | `/prevention`, `/admin/ressources`, actions de l'école `/ecole/` |
| Dépôt d'un signalement | `/signaler` (anonyme), `/dossiers/nouveau` |
| Transmission des preuves | Formulaire de signalement + page du dossier |
| Évaluation et priorisation | `services.evaluer_urgence` + file `/acteur/` |
| Orientation | Page dossier acteur (suggestions + choix), page urgence |
| Suivi des dossiers | `/dossiers/<ref>`, `/suivi/dossier`, historique acteur |
| Gestion des acteurs habilités | Validation des comptes `/admin/utilisateurs` |

### Règles de gestion (à reprendre en 4.6)

1. **RG1** — Un mineur s'inscrit avec un pseudonyme et une tranche d'âge, sans nom, e-mail ni téléphone.
2. **RG2** — Un signalement peut être déposé sans compte ; une référence et un code secret (stocké haché) permettent de le suivre.
3. **RG3** — Les comptes « établissement » et « acteur habilité » sont inactifs jusqu'à leur validation par l'administrateur.
4. **RG4** — Un parent ne voit un dossier que si le mineur est lié à son compte (code de liaison) **et** a choisi de le partager.
5. **RG5** — Un établissement ne voit que les dossiers qu'il a déclarés ou que l'élève a partagés avec lui.
6. **RG6** — Seuls les acteurs habilités et l'administrateur accèdent au contenu de tous les dossiers.
7. **RG7** — Chaque dossier reçoit un niveau d'urgence (faible, moyenne, élevée, critique) selon un barème ; un danger immédiat déclaré entraîne toujours « critique ».
8. **RG8** — L'acteur peut réévaluer manuellement l'urgence ; la modification est tracée.
9. **RG9** — Les notes internes ne sont jamais visibles du déclarant.
10. **RG10** — Chaque preuve reçoit une empreinte SHA-256 au dépôt ; une preuve dont l'empreinte ne correspond plus est signalée « altérée ».
11. **RG11** — Chaque consultation de dossier ou de preuve est inscrite au journal d'audit.
12. **RG12** — Un dossier clôturé est supprimé après la durée de conservation définie.

### Barème d'urgence

| Critère | Points |
|---|---|
| Danger immédiat déclaré | +50 (et niveau critique forcé) |
| Contenu intime diffusé ou menacé | +35 |
| Catégorie : chantage / contenu intime | +30 |
| Catégorie : menaces | +25 |
| Catégorie : usurpation / harcèlement collectif | +15 |
| Catégorie : humiliation / rumeurs | +10 |
| Catégorie : insultes / exclusion / autre | +5 |
| Auteur adulte | +15 |
| Faits quasi quotidiens / répétés | +15 / +8 |
| Détection : catégorie critique / abusif / à vérifier | +25 / +15 / +5 |
| Victime de moins de 13 ans | +5 |

Seuils : **≥ 70 critique**, **≥ 45 élevée**, **≥ 20 moyenne**, sinon faible.

## Chapitre 5 — Conception et réalisation

| Section | Où |
|---|---|
| 5.1 Architecture | Application Flask monolithique en couches : routes (présentation) → services (métier) → modèles (données) ; module de détection séparé |
| 5.2 Technologies | Flask 3, SQLAlchemy, Jinja2/Bootstrap 5, scikit-learn, cryptography, SQLite/PostgreSQL |
| 5.3 Base de données | `models.py` — tables : utilisateurs, liens_parentaux, etablissements, structures, signalements, preuves, suivis, ressources, actions_sensibilisation, journal_audit |
| 5.4 Interfaces | `templates/` — un dossier par espace |
| 5.5 Fonctionnalités | `services.py`, `routes/`, `detection/` |
| 5.6 Sécurisation | `security.py` + README § 3 |

### Architecture (schéma à redessiner)

```
Navigateur (mineur, parent, école, acteur, admin)
        │ HTTPS
        ▼
Flask ── routes/ (contrôle d'accès, CSRF)
        │
        ├── services.py ── evaluer_urgence, preuves, suivi, orientation
        │        │
        │        └── detection/ ── lexique FR/wolof + TF-IDF/régression logistique
        │
        ├── security.py ── chiffrement Fernet, journal d'audit chaîné
        │
        ▼
SQLAlchemy ── SQLite / PostgreSQL (champs sensibles chiffrés)
Disque ────── instance/preuves/*.bin (fichiers chiffrés)
```

## Chapitre 6 — Tests et évaluation

| Section | Où |
|---|---|
| 6.2 Tests fonctionnels | `tests/test_signalements.py`, `tests/test_pages.py` |
| 6.3 Sécurité et confidentialité | `tests/test_securite.py` : chiffrement en base et sur disque, altération du journal, verrouillage, rôles, CSRF, en-têtes |
| 6.4 Utilisabilité | À mener avec des utilisateurs (questionnaire SUS conseillé) ; tests avec des adultes jouant le rôle des mineurs si l'autorisation n'est pas obtenue |
| 6.5 Détection assistée | `docs/evaluation_detection.md` (généré par `flask --app run evaluate`) |
