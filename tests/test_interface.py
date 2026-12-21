"""Interface : accessibilité, traduction wolof, CSP stricte, filtres de la file."""
import re

import pytest

from app.models import Signalement

PAGES_PUBLIQUES = ["/", "/urgence", "/prevention", "/signaler", "/suivi", "/connexion", "/inscription", "/confidentialite"]


@pytest.mark.parametrize("url", PAGES_PUBLIQUES)
def test_aucun_style_en_ligne(client, url):
    """La CSP interdit les styles en ligne : aucun attribut style="" ne doit subsister."""
    html = client.get(url).get_data(as_text=True)
    assert not re.search(r'\sstyle="', html), url


def test_csp_stricte(client):
    csp = client.get("/").headers["Content-Security-Policy"]
    assert "'unsafe-inline'" not in csp
    assert "object-src 'none'" in csp


def test_lien_evitement_et_contenu(client):
    html = client.get("/").get_data(as_text=True)
    assert 'href="#contenu"' in html and 'id="contenu"' in html


def test_formulaire_en_wolof(client):
    client.get("/langue/wo")
    html = client.get("/signaler").get_data(as_text=True)
    assert "Tëkkaaral" in html            # catégorie « Menaces »
    assert "Kan moo def yëgle bii ?" in html
    assert "Âge de la victime" not in html
    assert 'lang="wo"' in html


def test_pages_jeune_en_wolof(login):
    c = login("lion_de_teranga")
    c.get("/langue/wo")
    html = c.get("/mineur/").get_data(as_text=True)
    assert "Boole ak sa waajur" in html
    assert "Lier un parent" not in html


def test_erreur_404_traduite(client):
    r = client.get("/nexiste-pas")
    assert r.status_code == 404
    assert "existe pas ou a été déplacée" in r.get_data(as_text=True)


def test_file_non_assignes(login):
    c = login("acteur.cape")
    html = c.get("/acteur/?libre=1&statut=tous").get_data(as_text=True)
    for s in Signalement.query.all():
        if s.acteur_id is not None:
            assert s.reference not in html
    assert "Non assignés" in html and "Tout réinitialiser" in html


def test_file_pagination(login):
    c = login("acteur.cape")
    assert c.get("/acteur/?page=999").status_code == 200
