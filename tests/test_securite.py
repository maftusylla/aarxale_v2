import os

from sqlalchemy import text

from app.extensions import db
from app.models import JournalAudit, Preuve, Signalement, User
from app.security import verify_audit_chain


def test_mot_de_passe_hache(app):
    u = User.query.filter_by(pseudonyme="admin").first()
    assert "Demo2026!" not in u.password_hash
    assert u.check_password("Demo2026!")


def test_description_chiffree_en_base(app):
    brut = db.session.execute(text("SELECT description FROM signalements LIMIT 1")).scalar()
    s = Signalement.query.first()
    assert brut != s.description
    assert brut.startswith("gAAAA")  # jeton Fernet


def test_preuve_chiffree_sur_disque(app, login):
    import io

    c = login("etoile221")
    s = Signalement.query.filter_by(declarant_id=User.query.filter_by(pseudonyme="etoile221").first().id).first()
    contenu = b"capture d'ecran originale"
    c.post(f"/dossiers/{s.reference}", data={"action": "preuve_fichier", "fichier": (io.BytesIO(contenu), "capture.png")},
           content_type="multipart/form-data")
    p = Preuve.query.filter_by(type="fichier").order_by(Preuve.id.desc()).first()
    with open(os.path.join(app.config["EVIDENCE_DIR"], p.fichier_stocke), "rb") as f:
        sur_disque = f.read()
    assert contenu not in sur_disque
    # l'acteur récupère l'original intact
    c = login("acteur.cape")
    r = c.get(f"/acteur/preuve/{p.id}?telecharger=1")
    assert r.status_code == 200 and r.data == contenu


def test_journal_chaine_detecte_alteration(app):
    ok, _ = verify_audit_chain()
    assert ok
    e = JournalAudit.query.order_by(JournalAudit.id).offset(2).first()
    e.details = "modifié après coup"
    db.session.commit()
    ok, bad = verify_audit_chain()
    assert not ok and bad == e.id


def test_verrouillage_apres_echecs(client, app):
    for _ in range(app.config["MAX_LOGIN_ATTEMPTS"]):
        client.post("/connexion", data={"identifiant": "parent.demo", "mot_de_passe": "faux"})
    r = client.post("/connexion", data={"identifiant": "parent.demo", "mot_de_passe": "Demo2026!"})
    assert r.status_code == 429


def test_controle_acces_par_role(login):
    c = login("etoile221")
    assert c.get("/acteur/").status_code == 403
    assert c.get("/admin/").status_code == 403
    c = login("acteur.cape")
    assert c.get("/admin/").status_code == 403
    assert c.get("/acteur/").status_code == 200


def test_anonyme_redirige_vers_connexion(client):
    r = client.get("/acteur/")
    assert r.status_code == 302 and "/connexion" in r.headers["Location"]


def test_csrf_actif_hors_tests(app):
    app.config["WTF_CSRF_ENABLED"] = True
    c = app.test_client()
    r = c.post("/connexion", data={"identifiant": "admin", "mot_de_passe": "Demo2026!"})
    assert r.status_code == 400
    app.config["WTF_CSRF_ENABLED"] = False


def test_entetes_securite(client):
    r = client.get("/")
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["Cache-Control"] == "no-store"


def test_mineur_sans_email(app, client):
    client.post("/inscription", data={"role": "mineur", "pseudonyme": "test_jeune", "email": "x@y.sn",
                                      "tranche_age": "13-15 ans", "mot_de_passe": "Secret123", "confirmation": "Secret123",
                                      "accepte": "1"})
    u = User.query.filter_by(pseudonyme="test_jeune").first()
    assert u is not None and u.email is None and u.code_liaison


def test_acteur_inscrit_inactif(app, client):
    client.post("/inscription", data={"role": "acteur", "pseudonyme": "nouvel.acteur", "email": "a@b.sn",
                                      "mot_de_passe": "Secret123", "confirmation": "Secret123", "accepte": "1"})
    u = User.query.filter_by(pseudonyme="nouvel.acteur").first()
    assert u and not u.actif
    r = client.post("/connexion", data={"identifiant": "nouvel.acteur", "mot_de_passe": "Secret123"})
    assert r.status_code == 403
