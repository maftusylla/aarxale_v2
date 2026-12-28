"""CRUD administrateur : formulaires sur pages dédiées, pagination, suppression protégée."""
from app.models import Etablissement, Ressource, Structure, User


def _csrf_off(app):
    app.config["WTF_CSRF_ENABLED"] = False


def test_structure_creer_modifier_supprimer(app, login):
    _csrf_off(app)
    c = login("admin")
    r = c.post("/admin/structures/nouveau", data={"nom": "Structure test", "type": "ong", "actif": "1"})
    assert r.status_code == 302
    st = Structure.query.filter_by(nom="Structure test").first()
    assert st
    c.post(f"/admin/structures/{st.id}/modifier", data={"nom": "Structure renommée", "type": "ong", "actif": "1"})
    assert Structure.query.get(st.id).nom == "Structure renommée"
    c.post(f"/admin/structures/{st.id}/supprimer")
    assert Structure.query.get(st.id) is None


def test_etablissement_supprimer_refuse_si_rattache(app, login):
    _csrf_off(app)
    c = login("admin")
    e = User.query.filter_by(pseudonyme="ecole.pikine").first().etablissement
    c.post(f"/admin/etablissements/{e.id}/supprimer")
    assert Etablissement.query.get(e.id) is not None


def test_ressource_creer_et_supprimer(app, login):
    _csrf_off(app)
    c = login("admin")
    c.post("/admin/ressources/nouveau", data={"titre": "Guide test", "contenu": "Texte", "publie": "1"})
    r = Ressource.query.filter_by(titre="Guide test").first()
    assert r and r.slug
    c.post(f"/admin/ressources/{r.id}/supprimer")
    assert Ressource.query.get(r.id) is None


def test_utilisateur_creer_et_modifier(app, login):
    _csrf_off(app)
    c = login("admin")
    c.post("/admin/utilisateurs/nouveau", data={"role": "acteur", "pseudonyme": "nouvel.acteur", "mot_de_passe": "Mot2Passe!Solide42"})
    u = User.query.filter_by(pseudonyme="nouvel.acteur").first()
    assert u
    c.post(f"/admin/utilisateurs/{u.id}/modifier", data={"nom_affiche": "Nouvel Acteur"})
    assert User.query.get(u.id).nom_affiche == "Nouvel Acteur"


def test_liste_paginee(login):
    c = login("admin")
    assert c.get("/admin/utilisateurs?page=99").status_code == 200
    assert c.get("/admin/ressources?q=guide").status_code == 200
