"""Règles de sécurité ajoutées et pages découpées des dossiers."""
import io

from flask import g

from app.extensions import db
from app.models import LienParental, Preuve, Signalement, Suivi, User
from tests.conftest import connecter


def _dossier_de(pseudo):
    u = User.query.filter_by(pseudonyme=pseudo).first()
    return Signalement.query.filter_by(declarant_id=u.id).first()


def test_pages_du_dossier_acteur(login):
    ref = Signalement.query.first().reference
    c = login("acteur.cape")
    for suite in ("", "/preuves", "/detection", "/echanges", "/traitement"):
        r = c.get(f"/acteur/dossier/{ref}{suite}")
        assert r.status_code == 200 and 'aria-current="page"' in r.get_data(as_text=True), suite
    assert c.get(f"/acteur/dossier/{ref}/inconnu").status_code == 404
    r = c.post(f"/acteur/dossier/{ref}", data={"action": "note", "contenu": "Suivi interne"})
    assert r.headers["Location"].endswith("/echanges")


def test_pages_du_dossier_declarant(login):
    ref = _dossier_de("etoile221").reference
    c = login("etoile221")
    for suite in ("", "/preuves", "/recit"):
        assert c.get(f"/dossiers/{ref}{suite}").status_code == 200, suite
    assert login("lion_de_teranga").get(f"/dossiers/{ref}/preuves").status_code == 403


def test_dossier_clos_refuse_les_depots(login):
    s = _dossier_de("etoile221")
    s.statut = "clos"
    db.session.commit()
    avant = (Suivi.query.count(), Preuve.query.count())
    c = login("etoile221")
    c.post(f"/dossiers/{s.reference}", data={"action": "message", "contenu": "encore"})
    c.post(f"/dossiers/{s.reference}", data={"action": "preuve_texte", "texte": "encore"})
    assert (Suivi.query.count(), Preuve.query.count()) == avant


def test_pas_de_redirection_externe(client):
    r = client.get("/langue/fr", headers={"Referer": "https://pirate.example/x"})
    assert "pirate.example" not in r.headers["Location"]
    r = client.get("/langue/fr", headers={"Referer": "http://localhost/urgence"})
    assert r.headers["Location"].endswith("/urgence")


def test_changement_de_mot_de_passe_ferme_toutes_les_sessions(app):
    ici, ailleurs = app.test_client(), app.test_client()
    connecter(ici, "etoile221")
    connecter(ailleurs, "etoile221")
    ici.post("/mot-de-passe", data={"actuel": "Demo2026!", "nouveau": "Nouveau2026!", "confirmation": "Nouveau2026!"})
    g.pop("_login_user", None)  # le contexte du test garde l'utilisateur en cache entre deux clients
    assert ailleurs.get("/mineur/").status_code == 302
    g.pop("_login_user", None)
    assert ici.get("/mineur/").status_code == 302  # la session qui change le mot de passe aussi
    g.pop("_login_user", None)
    assert connecter(ici, "etoile221", "Nouveau2026!").request.path == "/mineur/"


def test_limite_des_essais_de_suivi(client):
    codes = [client.post("/suivi", data={"reference": "AX-0000-AAAAAA", "code": "AAAAAAAA"}).status_code for _ in range(31)]
    assert codes[0] == 400 and codes[-1] == 429


def test_parent_retire_ne_peut_pas_revenir_avec_l_ancien_code(login):
    awa = User.query.filter_by(pseudonyme="etoile221").first()
    ancien = awa.code_liaison
    lien = LienParental.query.filter_by(mineur_id=awa.id, actif=True).first()
    login("etoile221").post(f"/mineur/parents/{lien.id}/retirer")
    login("parent.demo").post("/parent/lier", data={"code": ancien})
    assert not LienParental.query.filter_by(mineur_id=awa.id, actif=True).first()


def test_type_de_preuve_fixe_par_le_serveur(login):
    s = _dossier_de("etoile221")
    c = login("etoile221")
    c.post(f"/dossiers/{s.reference}", content_type="multipart/form-data",
           data={"action": "preuve_fichier", "fichier": (io.BytesIO(b"<svg onload=x>"), "a.png", "image/svg+xml")})
    p = Preuve.query.filter_by(type="fichier").order_by(Preuve.id.desc()).first()
    assert p.mime == "image/png"
    r = login("acteur.cape").get(f"/acteur/preuve/{p.id}")
    assert r.mimetype == "image/png" and "sandbox" in r.headers["Content-Security-Policy"]


def test_ecole_sans_etablissement_ne_voit_rien_des_autres(login):
    ecole = User.query.filter_by(pseudonyme="ecole.pikine").first()
    ecole.etablissement_id = None
    s = Signalement.query.filter(Signalement.declarant_id != ecole.id).first() or Signalement.query.first()
    s.etablissement_id, s.partage_ecole = None, True
    db.session.commit()
    assert s.reference not in login("ecole.pikine").get("/ecole/").get_data(as_text=True)


def test_action_de_sensibilisation_sur_sa_page(login):
    c = login("ecole.pikine")
    assert c.get("/ecole/sensibilisation").status_code == 200
    c.post("/ecole/sensibilisation", data={"titre": "Causerie 4e B"})
    assert "Causerie 4e B" in c.get("/ecole/").get_data(as_text=True)


def test_dossier_partage_en_lecture_seule(login):
    enfant = User.query.filter_by(pseudonyme="etoile221").first()
    parent = User.query.filter_by(pseudonyme="parent.demo").first()
    s = Signalement.query.filter(Signalement.victime_id == enfant.id, Signalement.declarant_id == enfant.id).first()
    s.partage_parents, s.statut = True, "nouveau"
    db.session.commit()
    avant = (len(s.preuves), len(s.suivis_visibles()))

    c = login("parent.demo")
    page = c.get(f"/dossiers/{s.reference}")
    assert page.status_code == 200 and "lecture seule" in page.get_data(as_text=True)
    assert 'name="action"' not in page.get_data(as_text=True)
    assert 'name="action"' not in c.get(f"/dossiers/{s.reference}/preuves").get_data(as_text=True)
    for donnees in ({"action": "message", "contenu": "Coucou"}, {"action": "preuve_texte", "texte": "Ajout"},
                    {"action": "preuve_fichier"}):
        assert c.post(f"/dossiers/{s.reference}", data=donnees).status_code == 403, donnees["action"]
    db.session.refresh(s)
    assert (len(s.preuves), len(s.suivis_visibles())) == avant
    assert parent.id not in (s.declarant_id, s.victime_id)
