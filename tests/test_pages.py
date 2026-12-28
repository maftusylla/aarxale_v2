"""Test de fumée : toutes les pages s'affichent pour chaque rôle."""
import pytest

from app.models import Preuve, Ressource, Signalement

PUBLIQUES = ["/", "/urgence", "/prevention", "/prevention?pour=parent", "/confidentialite", "/signaler", "/suivi",
             "/connexion", "/inscription", "/langue/wo"]


@pytest.mark.parametrize("url", PUBLIQUES)
def test_pages_publiques(client, url):
    assert client.get(url, follow_redirects=True).status_code == 200


def test_ressource(client):
    r = Ressource.query.first()
    assert client.get(f"/prevention/{r.slug}").status_code == 200


def test_wolof(client):
    client.get("/langue/wo")
    assert "Yëgle" in client.get("/").get_data(as_text=True)


@pytest.mark.parametrize("pseudo,urls", [
    ("etoile221", ["/mineur/", "/dossiers/nouveau", "/mot-de-passe"]),
    ("parent.demo", ["/parent/", "/dossiers/nouveau"]),
    ("ecole.pikine", ["/ecole/", "/dossiers/nouveau"]),
    ("acteur.cape", ["/acteur/", "/acteur/?statut=tous", "/acteur/?urgence=critique", "/acteur/analyse"]),
    ("admin", ["/admin/", "/admin/utilisateurs", "/admin/utilisateurs?attente=1", "/admin/etablissements",
               "/admin/structures", "/admin/structures/nouveau", "/admin/structures/1/modifier", "/admin/ressources",
               "/admin/ressources/nouveau", "/admin/ressources/1/modifier", "/admin/etablissements/nouveau",
               "/admin/etablissements/1/modifier", "/admin/utilisateurs/nouveau", "/admin/utilisateurs/1/modifier",
               "/admin/journal", "/admin/modele", "/acteur/"]),
])
def test_pages_par_role(login, pseudo, urls):
    c = login(pseudo)
    for url in urls:
        assert c.get(url).status_code == 200, url


def test_pages_dossier_acteur(login):
    c = login("acteur.cape")
    for s in Signalement.query.all():
        assert c.get(f"/acteur/dossier/{s.reference}").status_code == 200
        assert c.get(f"/acteur/dossier/{s.reference}/rapport").status_code == 200


def test_outil_analyse(login):
    c = login("acteur.cape")
    r = c.post("/acteur/analyse", data={"texte": "Dinaa la rey"})
    assert "Probablement abusif" in r.get_data(as_text=True)


def test_admin_entraine_et_evalue(login):
    c = login("admin")
    assert c.post("/admin/modele", data={"action": "entrainer"}).status_code == 200
    r = c.post("/admin/modele", data={"action": "evaluer"})
    assert "Matrice de confusion" in r.get_data(as_text=True)


def test_sonde_de_disponibilite(client):
    r = client.get("/sante")
    assert r.status_code == 200 and r.get_json() == {"statut": "ok"}
