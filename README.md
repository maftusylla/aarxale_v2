# AarXale — prévention, signalement et suivi du cyberharcèlement des mineurs

Prototype réalisé pour le mémoire **« Cyberharcèlement et protection des mineurs en ligne : cadre juridique et solutions techniques »**.
*Aar xale* veut dire « protéger l'enfant » en wolof.

Stack : **Python 3.11+ · Flask 3 · SQLAlchemy (SQLite → PostgreSQL) · Jinja2 + Bootstrap 5 · scikit-learn · cryptography (Fernet)**.
Toutes les ressources (Bootstrap, icônes, Chart.js) sont servies localement : l'application fonctionne **sans internet**, ce qui est utile pour une démonstration en soutenance.

---

## 1. Installation (5 minutes)

```bash
python3 -m venv .venv
# Windows : .venv\Scripts\activate     Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # puis modifier SECRET_KEY

flask --app run init-db         # crée les tables (base existante d'une ancienne version : init-db --reset)
flask --app run train           # entraîne le modèle de détection
flask --app run seed            # données de démonstration
python run.py                   # http://127.0.0.1:5000
```

### Comptes de démonstration (mot de passe : `Demo2026!`)

| Rôle | Identifiant | Ce qu'on peut montrer |
|---|---|---|
| Mineur | `etoile221` | Ses dossiers, code de liaison parent, choix du partage |
| Mineur (wolof) | `lion_de_teranga` | Interface en wolof, dossier de menaces en wolof |
| Parent | `parent.demo` | Dossiers partagés par l'enfant lié, liaison par code |
| Établissement | `ecole.pikine` | Dossiers partagés avec l'école, statistiques, actions de sensibilisation |
| Acteur habilité | `acteur.cape` | File triée par urgence, détection, preuves, orientation, rapport |
| Administrateur | `admin` | Tableau de bord, comptes, structures, ressources, journal d'audit, modèle |

Le **signalement anonyme** se teste sans compte : bouton « Signaler sans compte », puis « Suivre mon signalement » avec la référence et le code obtenus.

---

## 2. Fonctionnalités

**Espace public / mineur**
- Signalement anonyme ou depuis un compte, formulaire simple (catégories, application, fréquence, auteur, danger immédiat, contenu intime).
- Dépôt de preuves (captures, PDF, audio, vidéo) et de messages copiés-collés.
- Suivi du dossier : étapes, échanges avec l'acteur, orientation.
- Bouton « Quitter vite » (et Maj+Échap), bandeau d'urgence 116 / 17, page « Danger immédiat ».
- Interface en français et en **wolof**, fiches de prévention.
- Le mineur décide si ses parents et/ou son établissement voient chaque dossier.

**Espace acteur habilité**
- File des dossiers triée par **niveau d'urgence** calculé (barème explicable).
- Détection assistée : score, catégories, termes repérés, détail du calcul.
- Preuves déchiffrées à la demande, avec **vérification d'intégrité SHA-256**.
- Statuts, notes internes (invisibles du déclarant), messages, orientation avec suggestions.
- Rapport imprimable (PDF via le navigateur) avec empreintes des preuves.
- Outil de test de la détection.

**Administration** : statistiques (Chart.js), validation des comptes professionnels, établissements, structures d'orientation, ressources, **journal d'audit chaîné**, entraînement et évaluation du modèle.

---

## 3. Sécurité et protection des données (chap. 5.6)

| Exigence | Mise en œuvre | Fichier |
|---|---|---|
| Suivi anonyme | Essais de code comptés par référence en base (5 échecs → blocage 15 min), donc non contournables en changeant de navigateur ; le niveau d'urgence fixé par un acteur n'est jamais écrasé par une nouvelle analyse | `services.py` |
| Authentification | Mots de passe hachés (PBKDF2/scrypt, Werkzeug), verrouillage après 5 échecs pendant 15 min, session régénérée à la connexion, expiration à 30 min | `routes/auth.py`, `models.py` |
| Contrôle d'accès | Rôles (RBAC) + règles par dossier (`Signalement.peut_voir`) ; comptes école et acteur activés par l'admin | `security.py`, `models.py` |
| Chiffrement | Descriptions, messages et preuves texte chiffrés en base (Fernet = AES-128-CBC + HMAC-SHA256) ; fichiers chiffrés sur disque, hors du dossier public | `security.py`, `services.py` |
| Intégrité des preuves | Empreinte SHA-256 de l'original au dépôt, revérifiée à chaque consultation | `services.py` |
| Traçabilité | Journal d'audit dont chaque entrée contient le hash de la précédente ; toute altération est détectée. Adresse IP tronquée (/24) et uniquement pour les comptes connectés ; aucune pour un signalement anonyme | `security.py`, `flask --app run verify-audit` |
| Minimisation | Mineur = pseudonyme + tranche d'âge, sans e-mail ; signalement anonyme avec code haché | `routes/auth.py`, `services.py` |
| Conservation limitée | `flask --app run purge` supprime les dossiers clôturés depuis plus de `RETENTION_DAYS` jours | `services.py` |
| Web | Protection CSRF, CSP stricte (aucun script ni style en ligne), X-Frame-Options, no-store, taille d'envoi limitée (aussi vérifiée côté navigateur), extensions filtrées | `__init__.py`, `config.py` |

> **Configuration.** `APP_ENV=production` refuse de démarrer avec la `SECRET_KEY` par défaut et active `SESSION_COOKIE_SECURE`. `run.py` écoute sur `127.0.0.1` et le mode debug est désactivé par défaut (`HOST`, `PORT`, `FLASK_DEBUG` dans `.env`).

> ⚠️ **La clé de chiffrement** est créée dans `instance/fernet.key` au premier lancement. Si elle est perdue, les données chiffrées deviennent illisibles. En production, fournissez-la via `FERNET_KEY` et sauvegardez-la à part.

---

## 3 bis. Accessibilité et langues

- **Contrastes WCAG AA** : couleurs définies comme variables dans `static/css/app.css` ; l'orange vif est réservé au décor, les boutons utilisent `--ax-accent-700`.
- **Lecteurs d'écran** : lien « Aller au contenu », étapes du signalement annoncées (`aria-live`) avec focus sur le titre, groupes de choix étiquetés, icônes décoratives masquées.
- **Mouvement réduit** respecté (`prefers-reduced-motion`).
- **Quitter vite** : flottant en bas de l'écran sur téléphone, raccourci Maj + Échap.
- **Wolof** : tous les écrans jeunes/publics passent par `t()` (textes) et `tl()` (catégories, statuts, fréquences…) dans `app/i18n.py`.
- Espace pro : filtres actifs en puces, envoi automatique des filtres, pagination (25 par page), alerte en tête de dossier si une preuve est altérée, confirmation avant clôture ou désactivation.

---

## 4. Détection assistée (chap. 5.5 et 6.5)

- `app/detection/lexique.py` : lexique pondéré **français / wolof** (insulte, menace, chantage, incitation, humiliation, exclusion).
- `app/detection/detecteur.py` : normalisation (accents, ë/ñ, lettres répétées, « leet speak »), score lexical, modèle **TF-IDF sur n-grammes de caractères + régression logistique**, score hybride.
- `app/detection/data/corpus_demo.csv` : 157 messages annotés (FR, wolof, mélange), avec des **pièges** (« je vais te tuer à FIFA »).
- `flask --app run evaluate` écrit `docs/evaluation_detection.md` : découpage 75/25, comparaison lexique / modèle / hybride, validation croisée à 5 plis, résultats par langue, liste des erreurs. Ce rapport peut être repris tel quel dans la section 6.5.

La détection ne s'applique qu'aux contenus **transmis volontairement** par le déclarant : la plateforme ne surveille aucune conversation. Elle **priorise** les dossiers, la décision reste humaine.

---

## 5. Passer à PostgreSQL

```bash
pip install psycopg2-binary
docker compose up -d     # ou un PostgreSQL déjà installé
# dans .env :
DATABASE_URL=postgresql+psycopg2://aarxale:aarxale@localhost:5432/aarxale
flask --app run init-db && flask --app run seed
```

---

## 6. Tests

```bash
pytest -q        # 72 tests : détection, sécurité, contrôle d'accès, parcours complets, pages, corrections
```

---

## 7. Arborescence

```
app/
  __init__.py        fabrique Flask, en-têtes de sécurité, filtres
  models.py          modèle de données (chap. 5.3)
  services.py        règles de gestion : urgence, preuves, suivi, orientation
  security.py        chiffrement, RBAC, journal d'audit chaîné
  i18n.py            textes français / wolof
  detection/         lexique, détecteur hybride, entraînement, évaluation, corpus
  routes/            public, auth, dossiers, mineur, parent, ecole, acteur, admin
  templates/         interfaces Jinja2
  static/            CSS, JS, bibliothèques locales
docs/                correspondance avec le mémoire, rapport d'évaluation
tests/               pytest
```

## 8. À compléter avant une utilisation réelle

- Coordonnées des structures d'orientation (seuls le 116 et le 17 sont renseignés) : menu Gestion › Structures.
- Relecture des textes wolof par des locuteurs (notamment les libellés ajoutés dans `LIBELLES_WO` et la seconde partie de `TEXTES`), puis test avec des élèves.
- Corpus réel, anonymisé et annoté par plusieurs personnes, pour remplacer le corpus de démonstration.
- Déclaration du traitement auprès de la CDP, HTTPS, sauvegardes chiffrées.
