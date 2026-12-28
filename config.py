"""Configuration de l'application AarXale.

Les valeurs sensibles se lisent dans les variables d'environnement (fichier .env).
En développement, SQLite suffit ; en production on passe à PostgreSQL en
changeant uniquement DATABASE_URL.
"""
import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")

CLE_PAR_DEFAUT = "dev-change-moi-en-production"


def url_base_de_donnees(url):
    """Force le pilote psycopg2 pour PostgreSQL (SQLAlchemy 2.1 choisit sinon psycopg v3)
    et accepte les anciennes URL « postgres:// » fournies par certains hébergeurs."""
    for prefixe in ("postgres://", "postgresql://"):
        if url.startswith(prefixe):
            return "postgresql+psycopg2://" + url[len(prefixe):]
    return url


class Config:
    # « production » impose une clé secrète propre et des cookies Secure (voir create_app).
    APP_ENV = os.environ.get("APP_ENV", "development")
    SECRET_KEY = os.environ.get("SECRET_KEY", CLE_PAR_DEFAUT)

    # SQLite en dev -> PostgreSQL en prod :
    # DATABASE_URL=postgresql+psycopg2://user:motdepasse@localhost:5432/aarxale
    SQLALCHEMY_DATABASE_URI = url_base_de_donnees(
        os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(INSTANCE_DIR, "aarxale.db"))
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Base distante qui se met en veille (Neon) : vérifie la connexion avant usage et la renouvelle régulièrement.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 300}

    # Clé de chiffrement des données sensibles (Fernet, 32 octets base64).
    # Si absente, une clé est générée dans instance/fernet.key au premier lancement.
    FERNET_KEY = os.environ.get("FERNET_KEY")

    # Preuves numériques : stockées chiffrées, hors du dossier static.
    # « disk » (développement) ou « db » : contenu chiffré stocké dans la base (hébergeur sans disque persistant)
    EVIDENCE_STORAGE = os.environ.get("EVIDENCE_STORAGE", "disk")
    EVIDENCE_DIR = os.environ.get("EVIDENCE_DIR", os.path.join(INSTANCE_DIR, "preuves"))
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 Mo par requête
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "pdf", "txt", "mp4", "mp3", "m4a", "ogg"}

    # Sessions
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "1" if APP_ENV == "production" else "0") == "1"
    REMEMBER_COOKIE_DURATION = timedelta(days=1)

    # Verrouillage après échecs de connexion
    MAX_LOGIN_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15

    # Accès au suivi anonyme : échecs tolérés par référence avant blocage
    TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"
    PROXY_HOPS = int(os.environ.get("PROXY_HOPS", "1"))  # nombre de proxys devant l'application
    MAX_TRACKING_ATTEMPTS = 5
    TRACKING_LOCKOUT_MINUTES = 15

    # Conservation des dossiers clôturés (jours) avant purge
    RETENTION_DAYS = int(os.environ.get("RETENTION_DAYS", "365"))

    # Modèle de détection
    MODEL_PATH = os.path.join(INSTANCE_DIR, "modele_detection.joblib")

    WTF_CSRF_TIME_LIMIT = None


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test"
