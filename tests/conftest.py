import os
import sys

import pytest
from cryptography.fernet import Fernet

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import TestConfig  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    from app import create_app
    from app.detection.detecteur import reinitialiser
    from app.detection.entrainement import entrainer
    from app.seed import seed

    class Cfg(TestConfig):
        EVIDENCE_DIR = str(tmp_path / "preuves")
        MODEL_PATH = str(tmp_path / "modele.joblib")
        FERNET_KEY = Fernet.generate_key()

    entrainer(sortie=Cfg.MODEL_PATH)
    reinitialiser()
    app = create_app(Cfg)
    with app.app_context():
        seed(avec_dossiers=True)
        yield app
        from app.extensions import db

        db.session.remove()
        db.drop_all()
    reinitialiser()


@pytest.fixture()
def client(app):
    return app.test_client()


def connecter(client, pseudo, mdp="Demo2026!"):
    return client.post("/connexion", data={"identifiant": pseudo, "mot_de_passe": mdp}, follow_redirects=True)


@pytest.fixture()
def login(client):
    def _login(pseudo, mdp="Demo2026!"):
        client.get("/deconnexion")
        r = connecter(client, pseudo, mdp)
        assert r.status_code == 200
        return client

    return _login
