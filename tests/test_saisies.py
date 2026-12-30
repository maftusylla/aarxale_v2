"""Contrôles de saisie, établissement hors liste et sessions."""
from datetime import date, timedelta

import pytest
from flask import g
from sqlalchemy import inspect, text

from app import _completer_schema
from app.extensions import db
from app.models import Etablissement, Signalement, User

from .conftest import connecter
from .test_signalements import FORM


def _dernier():
    return Signalement.query.order_by(Signalement.id.desc()).first()


def _envoyer(client, **champs):
    avant = Signalement.query.count()
    r = client.post("/signaler", data=dict(FORM, **champs))
    return r, Signalement.query.count() - avant


@pytest.mark.parametrize("champs", [
    {"description": " " * 20},
    {"description": "a" + " " * 20 + "b"},
    {"description": "\u200b" * 20},
    {"date_faits": (date.today() + timedelta(days=1)).isoformat()},
    {"date_faits": "1900-01-01"},
    {"etablissement_id": "autre", "etablissement_libre": "   "},
])
def test_saisie_refusee(client, champs):
    r, crees = _envoyer(client, **champs)
    assert r.status_code == 400 and crees == 0
    assert "data-erreurs=" in r.get_data(as_text=True)


def test_date_du_jour_acceptee_et_maximum_dans_le_formulaire(client):
    assert f'max="{date.today().isoformat()}"' in client.get("/signaler").get_data(as_text=True)
    _, crees = _envoyer(client, date_faits=date.today().isoformat())
    assert crees == 1


def test_etablissement_hors_liste(client):
    nombre = Etablissement.query.count()
    _envoyer(client, etablissement_id="autre", etablissement_libre="  École   Les Baobabs ")
    s = _dernier()
    assert s.etablissement_id is None and s.etablissement_libre == "École Les Baobabs"
    assert Etablissement.query.count() == nombre  # la liste officielle ne change pas


def test_nom_saisi_deja_dans_la_liste_est_rattache(client):
    e = Etablissement.query.first()
    _envoyer(client, etablissement_id="autre", etablissement_libre=f"  {e.nom.upper()}  ")
    s = _dernier()
    assert s.etablissement_id == e.id and s.etablissement_libre is None


def test_etablissement_inexistant_ignore(client):
    _, crees = _envoyer(client, etablissement_id="999999")
    assert crees == 1 and _dernier().etablissement_id is None


def test_colonne_ajoutee_a_une_base_existante(app):
    with db.engine.begin() as c:
        c.execute(text("ALTER TABLE signalements DROP COLUMN etablissement_libre"))
    _completer_schema()
    _completer_schema()  # sans effet la seconde fois
    assert "etablissement_libre" in {c["name"] for c in inspect(db.engine).get_columns("signalements")}


def test_reinitialisation_par_admin_ferme_les_sessions(app):
    admin, cible = app.test_client(), app.test_client()
    connecter(admin, "admin")
    connecter(cible, "acteur.cape")
    u = User.query.filter_by(pseudonyme="acteur.cape").first()
    admin.post(f"/admin/utilisateurs/{u.id}/modifier", data={"mot_de_passe": "Autre2026!", "email": u.email})
    g.pop("_login_user", None)  # utilisateur gardé en cache par le contexte du test
    assert cible.get("/acteur/").status_code == 302


def test_admin_qui_change_son_mot_de_passe_est_deconnecte(app):
    ici, ailleurs = app.test_client(), app.test_client()
    connecter(ici, "admin")
    connecter(ailleurs, "admin")
    u = User.query.filter_by(pseudonyme="admin").first()
    ici.post(f"/admin/utilisateurs/{u.id}/modifier", data={"mot_de_passe": "Autre2026!", "email": u.email})
    g.pop("_login_user", None)
    assert ici.get("/admin/utilisateurs").status_code == 302
    g.pop("_login_user", None)
    assert ailleurs.get("/admin/utilisateurs").status_code == 302


def _inscrire(client, **champs):
    base = dict(role="mineur", pseudonyme="nouveau.jeune", mot_de_passe="Demo2026!", confirmation="Demo2026!",
                tranche_age="13-15 ans", accepte="1")
    return client.post("/inscription", data=dict(base, **champs))


def test_inscription_avec_etablissement_hors_liste_repris_au_signalement(client):
    assert _inscrire(client, etablissement_id="autre", etablissement_libre="École Les Baobabs").status_code == 302
    u = User.query.filter_by(pseudonyme="nouveau.jeune").first()
    assert u.etablissement_id is None and u.etablissement_libre == "École Les Baobabs"
    client.post("/dossiers/nouveau", data=FORM)
    assert _dernier().etablissement_libre == "École Les Baobabs"


def test_referent_hors_liste_non_activable_avant_rattachement(app):
    referent, admin = app.test_client(), app.test_client()
    _inscrire(referent, role="ecole", pseudonyme="ref.baobabs", email="ref@baobabs.sn",
              etablissement_id="autre", etablissement_libre="École Les Baobabs")
    u = User.query.filter_by(pseudonyme="ref.baobabs").first()
    connecter(admin, "admin")
    admin.post(f"/admin/utilisateurs/{u.id}/basculer")
    db.session.refresh(u)
    assert not u.actif
    admin.post(f"/admin/utilisateurs/{u.id}/modifier", data={"email": u.email, "ajouter_etablissement": "1"})
    db.session.refresh(u)
    assert u.etablissement.nom == "École Les Baobabs" and u.etablissement_libre is None
    admin.post(f"/admin/utilisateurs/{u.id}/basculer")
    db.session.refresh(u)
    assert u.actif


def test_saisie_conservee_sans_les_mots_de_passe(client):
    html = _inscrire(client, pseudonyme="a b", nom_affiche="Visible", mot_de_passe="SecretSaisi1",
                     confirmation="SecretSaisi1").get_data(as_text=True)
    assert 'id="saisie-refusee"' in html and "Visible" in html and "SecretSaisi1" not in html


@pytest.mark.parametrize("pseudo,url,data,champ", [
    (None, "/connexion", {"identifiant": "  ", "mot_de_passe": "x"}, "identifiant"),
    (None, "/suivi", {"reference": "  ", "code": "  "}, "reference"),
    ("parent.demo", "/parent/lier", {"code": "ZZZZZZZZ"}, "code"),
    ("ecole.pikine", "/ecole/sensibilisation", {"titre": "  ", "participants": "-3"}, "titre"),
    ("acteur.cape", "/acteur/analyse", {"texte": "    "}, "texte"),
    ("admin", "/admin/etablissements/nouveau", {"nom": "  "}, "nom"),
    ("admin", "/admin/structures/nouveau", {"nom": "X", "telephone": "abc"}, "telephone"),
    ("admin", "/admin/ressources/nouveau", {"titre": " ", "contenu": " "}, "titre"),
    ("admin", "/admin/utilisateurs/nouveau", {"role": "ecole", "pseudonyme": "x y"}, "pseudonyme"),
])
def test_refus_affiche_sur_le_champ(client, pseudo, url, data, champ):
    if pseudo:
        connecter(client, pseudo)
    r = client.post(url, data=data)
    assert r.status_code == (401 if url == "/connexion" else 400)
    assert f"&#34;{champ}&#34;" in r.get_data(as_text=True)


def test_message_vide_sur_un_dossier(client):
    connecter(client, "etoile221")
    client.post("/dossiers/nouveau", data=FORM)
    s = _dernier()
    r = client.post(f"/dossiers/{s.reference}", data={"action": "message", "contenu": "   "})
    assert r.status_code == 400 and "&#34;contenu&#34;" in r.get_data(as_text=True)


def test_etablissement_en_double_refuse(client):
    connecter(client, "admin")
    e = Etablissement.query.first()
    avant = Etablissement.query.count()
    r = client.post("/admin/etablissements/nouveau", data={"nom": e.nom.upper(), "commune": e.commune or ""})
    assert r.status_code == 400 and Etablissement.query.count() == avant


def test_journal_d_audit_sans_adresse_ip_a_l_ecran(app):
    client = app.test_client()
    connecter(client, "admin")
    assert "127.0.0.0" not in client.get("/admin/journal").get_data(as_text=True)
