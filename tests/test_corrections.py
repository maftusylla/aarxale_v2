"""Corrections issues de la revue du prototype (anonymat, urgence manuelle, suivi, configuration)."""
import re
from datetime import timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import JournalAudit, Signalement, utcnow
from app.security import anonymiser_ip
from app.services import analyser_dossier, ajouter_preuve_texte
from config import CLE_PAR_DEFAUT, TestConfig

from .test_signalements import FORM


def _signaler(client):
    r = client.post("/signaler", data=FORM, follow_redirects=True)
    html = r.get_data(as_text=True)
    ref = re.search(r"AX-\d{4}-[A-Z0-9]{6}", html).group(0)
    code = re.search(r"id=\"info-code\">([A-Z0-9]{8})", html).group(1)
    return ref, code


def test_anonymiser_ip():
    assert anonymiser_ip("203.0.113.57") == "203.0.113.0"
    assert anonymiser_ip("2001:db8:abcd:12::1") == "2001:db8:abcd::"
    assert anonymiser_ip(None) is None
    assert anonymiser_ip("pas une adresse") is None


def test_journal_sans_adresse_pour_action_anonyme(client):
    _signaler(client)
    entree = JournalAudit.query.filter_by(action="signalement_cree").order_by(JournalAudit.id.desc()).first()
    assert entree.role == "anonyme" and entree.ip is None


def test_journal_adresse_tronquee_pour_utilisateur_connecte(login):
    c = login("etoile221")
    entree = JournalAudit.query.filter_by(action="connexion").order_by(JournalAudit.id.desc()).first()
    assert entree.ip == "127.0.0.0"
    assert c is not None


def test_urgence_manuelle_non_ecrasee_par_une_analyse(app, login):
    s = Signalement.query.filter(Signalement.urgence == "critique").first()
    login("acteur.cape")
    r = login("acteur.cape").post(f"/acteur/dossier/{s.reference}", data={"action": "urgence", "urgence": "faible"})
    assert r.status_code in (200, 302)
    s = db.session.get(Signalement, s.id)
    assert s.urgence == "faible" and s.urgence_manuelle is True
    ajouter_preuve_texte(s, "Je vais te tuer, envoie les photos sinon je publie tout.")
    analyser_dossier(s)
    assert s.urgence == "faible"        # le niveau choisi par l'acteur est conservé
    assert s.score_urgence > 0          # le score et les motifs, eux, sont recalculés


def test_urgence_automatique_si_non_fixee(app):
    s = Signalement(categorie="chantage", frequence="continu", auteur_type="adulte_inconnu", description="Il me menace de publier ma photo.",
                    danger_immediat=False, contenu_intime=True, reference="AX-TEST-000001")
    analyser_dossier(s, commit=False)
    assert s.urgence_manuelle in (None, False) and s.urgence in ("elevee", "critique")


def test_suivi_bloque_par_reference_meme_sans_cookies(app, client):
    ref, code = _signaler(client)
    for _ in range(app.config["MAX_TRACKING_ATTEMPTS"]):
        autre_navigateur = app.test_client()  # nouveaux cookies à chaque essai
        assert autre_navigateur.post("/suivi", data={"reference": ref, "code": "MAUVAIS1"}).status_code == 400
    neuf = app.test_client()
    assert neuf.post("/suivi", data={"reference": ref, "code": code}).status_code == 429
    s = Signalement.query.filter_by(reference=ref).first()
    s.suivi_bloque_jusqua = utcnow() - timedelta(minutes=1)  # fin du blocage

    db.session.commit()
    ok = app.test_client().post("/suivi", data={"reference": ref, "code": code}, follow_redirects=True)
    assert ok.status_code == 200 and ref in ok.get_data(as_text=True)
    assert db.session.get(Signalement, s.id).essais_suivi == 0


def test_reference_inconnue_meme_reponse_qu_un_mauvais_code(client):
    ref, _ = _signaler(client)
    r1 = client.post("/suivi", data={"reference": "AX-2026-ZZZZZZ", "code": "MAUVAIS1"})
    r2 = client.post("/suivi", data={"reference": ref, "code": "MAUVAIS1"})
    assert r1.status_code == r2.status_code == 400


def test_code_de_suivi_retire_de_la_session_apres_confirmation(client):
    client.post("/signaler", data=FORM)
    with client.session_transaction() as sess:
        assert "dernier_signalement" in sess
    client.get("/signaler/confirmation")
    with client.session_transaction() as sess:
        assert "dernier_signalement" not in sess


def test_production_refuse_la_cle_par_defaut(tmp_path):
    class Prod(TestConfig):
        APP_ENV = "production"
        SECRET_KEY = CLE_PAR_DEFAUT
        FERNET_KEY = "x"
        EVIDENCE_DIR = str(tmp_path / "p")

    with pytest.raises(RuntimeError):
        create_app(Prod)

    class ProdSansFernet(Prod):
        SECRET_KEY = "une-vraie-cle-longue-et-aleatoire"
        FERNET_KEY = None

    with pytest.raises(RuntimeError):
        create_app(ProdSansFernet)

    from cryptography.fernet import Fernet

    class ProdOk(Prod):
        SECRET_KEY = "une-vraie-cle-longue-et-aleatoire"
        FERNET_KEY = Fernet.generate_key().decode()

    app_ok = create_app(ProdOk)
    assert app_ok.config["SECRET_KEY"].startswith("une-vraie")
    assert "Strict-Transport-Security" in app_ok.test_client().get("/sante").headers


def test_preuve_stockee_chiffree_en_base(app, login):
    import io

    from app.models import Preuve, User

    app.config["EVIDENCE_STORAGE"] = "db"
    c = login("etoile221")
    s = Signalement.query.filter_by(declarant_id=User.query.filter_by(pseudonyme="etoile221").first().id).first()
    contenu = b"capture d'ecran originale"
    c.post(f"/dossiers/{s.reference}", data={"action": "preuve_fichier", "fichier": (io.BytesIO(contenu), "capture.png")},
           content_type="multipart/form-data")
    p = Preuve.query.filter_by(type="fichier").order_by(Preuve.id.desc()).first()
    assert p.contenu_chiffre and contenu not in bytes(p.contenu_chiffre)
    r = login("acteur.cape").get(f"/acteur/preuve/{p.id}?telecharger=1")
    assert r.status_code == 200 and r.data == contenu


def test_url_postgresql_utilise_psycopg2():
    from config import url_base_de_donnees

    base = "utilisateur:mdp@hote.exemple/base?sslmode=require"
    assert url_base_de_donnees("postgresql://" + base) == "postgresql+psycopg2://" + base
    assert url_base_de_donnees("postgres://" + base) == "postgresql+psycopg2://" + base
    assert url_base_de_donnees("postgresql+psycopg2://" + base) == "postgresql+psycopg2://" + base
    assert url_base_de_donnees("sqlite:///x.db") == "sqlite:///x.db"


def test_csrf_https_accepte_un_formulaire_du_meme_site(tmp_path):
    """En HTTPS, Flask-WTF exige un Referer : la politique de référent doit le permettre."""
    class Https(TestConfig):
        WTF_CSRF_ENABLED = True
        SESSION_COOKIE_SECURE = False
        EVIDENCE_DIR = str(tmp_path / "p")

    app = create_app(Https)
    client = app.test_client()
    assert client.get("/connexion").headers["Referrer-Policy"] == "same-origin"
    page = client.get("/connexion", base_url="https://localhost").get_data(as_text=True)
    jeton = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page) or re.search(r'value="([^"]+)"[^>]*name="csrf_token"', page)
    r = client.post("/connexion", data={"identifiant": "x", "mdp": "y", "csrf_token": jeton.group(1)},
                    base_url="https://localhost", headers={"Referer": "https://localhost/connexion"})
    assert r.status_code != 400
    sans = client.post("/connexion", data={"identifiant": "x", "mdp": "y", "csrf_token": jeton.group(1)}, base_url="https://localhost")
    assert sans.status_code == 400
