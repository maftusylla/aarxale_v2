import io
import re

from app.extensions import db
from app.models import LienParental, Signalement, Structure, Suivi, User
from app.services import evaluer_urgence

FORM = {
    "categorie": "chantage",
    "plateforme": "Snapchat",
    "description": "Quelqu'un menace de publier ma photo si je n'envoie pas d'argent.",
    "messages_colles": "Paye sinon je publie la photo",
    "frequence": "plusieurs",
    "auteur_type": "adulte_inconnu",
    "declarant_type": "victime",
    "victime_tranche_age": "13-15 ans",
}


def test_signalement_anonyme_complet(client):
    r = client.post("/signaler", data=dict(FORM, danger_immediat="1", preuves=(io.BytesIO(b"img"), "cap.png")),
                    content_type="multipart/form-data", follow_redirects=True)
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "Code secret" in html
    ref = re.search(r"AX-\d{4}-[A-Z0-9]{6}", html).group(0)
    code = re.search(r"id=\"info-code\">([A-Z0-9]{8})", html).group(1)

    s = Signalement.query.filter_by(reference=ref).first()
    assert s.declarant_id is None and s.urgence == "critique"
    assert len(s.preuves) == 2  # fichier + messages collés
    assert code not in (s.code_suivi_hash or "")  # code stocké haché

    # la confirmation n'est affichée qu'une fois
    assert client.get("/signaler/confirmation").status_code == 302

    assert client.post("/suivi", data={"reference": ref, "code": "MAUVAIS1"}).status_code == 400
    r = client.post("/suivi", data={"reference": ref.lower(), "code": code.lower()}, follow_redirects=True)
    assert r.status_code == 200 and ref in r.get_data(as_text=True)
    client.post("/suivi/dossier", data={"action": "message", "contenu": "Il m'a encore écrit ce matin"})
    assert any(su.contenu == "Il m'a encore écrit ce matin" for su in s.suivis)


def test_formulaire_invalide(client):
    r = client.post("/signaler", data={"categorie": "inconnue", "description": "court"})
    assert r.status_code == 400


def test_bareme_urgence():
    s = Signalement(categorie="insultes", frequence="une_fois", auteur_type="eleve", danger_immediat=False, contenu_intime=False)
    assert evaluer_urgence(s, {"niveau": "aucun"})[0] == "faible"
    s = Signalement(categorie="chantage", frequence="plusieurs", auteur_type="adulte_inconnu", danger_immediat=False, contenu_intime=True)
    niveau, score, motifs = evaluer_urgence(s, {"critique": True})
    assert niveau == "critique" and score >= 70 and motifs


def test_partage_parent_respecte_choix_du_mineur(login):
    awa = User.query.filter_by(pseudonyme="etoile221").first()
    partage = Signalement.query.filter_by(victime_id=awa.id, partage_parents=True).first()
    prive = Signalement.query.filter_by(victime_id=awa.id, partage_parents=False).first()
    c = login("parent.demo")
    assert c.get(f"/dossiers/{partage.reference}").status_code == 200
    assert c.get(f"/dossiers/{prive.reference}").status_code == 403


def test_liaison_parent_par_code(login):
    modou = User.query.filter_by(pseudonyme="lion_de_teranga").first()
    c = login("parent.demo")
    c.post("/parent/lier", data={"code": modou.code_liaison})
    assert LienParental.query.filter_by(mineur_id=modou.id, actif=True).first()


def test_mineur_ne_voit_pas_les_dossiers_des_autres(login):
    modou = User.query.filter_by(pseudonyme="lion_de_teranga").first()
    s = Signalement.query.filter_by(victime_id=modou.id).first()
    c = login("etoile221")
    assert c.get(f"/dossiers/{s.reference}").status_code == 403


def test_ecole_voit_seulement_les_dossiers_partages(login):
    ecole = User.query.filter_by(pseudonyme="ecole.pikine").first()
    c = login("ecole.pikine")
    for s in Signalement.query.all():
        attendu = 200 if (s.declarant_id == ecole.id or (s.partage_ecole and s.etablissement_id == ecole.etablissement_id)) else 403
        assert c.get(f"/dossiers/{s.reference}").status_code == attendu, s.reference


def test_parcours_acteur(login):
    s = Signalement.query.filter_by(statut="nouveau").first()
    c = login("acteur.cape")
    acteur = User.query.filter_by(pseudonyme="acteur.cape").first()
    c.post(f"/acteur/dossier/{s.reference}", data={"action": "prendre"})
    db.session.refresh(s)
    assert s.acteur_id == acteur.id and s.statut == "en_analyse"

    c.post(f"/acteur/dossier/{s.reference}", data={"action": "note", "contenu": "Note confidentielle"})
    c.post(f"/acteur/dossier/{s.reference}", data={"action": "message", "contenu": "Bonjour, nous sommes là"})
    st = Structure.query.filter_by(type="ecoute").first()
    c.post(f"/acteur/dossier/{s.reference}", data={"action": "orienter", "structure_id": st.id})
    db.session.refresh(s)
    assert s.statut == "oriente" and s.structure_id == st.id
    # contenu chiffré (non déterministe) : on ne peut pas filtrer en SQL, on parcourt
    note = next(su for su in Suivi.query.filter_by(signalement_id=s.id).all() if su.contenu == "Note confidentielle")
    assert note and not note.visible_declarant
    assert note not in s.suivis_visibles()

    c.post(f"/acteur/dossier/{s.reference}", data={"action": "statut", "statut": "clos"})
    db.session.refresh(s)
    assert s.statut == "clos" and s.clos_le is not None


def test_mineur_signale_depuis_son_compte(login):
    c = login("etoile221")
    r = c.post("/dossiers/nouveau", data=dict(FORM, categorie="insultes", partage_ecole="1"), follow_redirects=True)
    assert r.status_code == 200
    s = Signalement.query.order_by(Signalement.id.desc()).first()
    awa = User.query.filter_by(pseudonyme="etoile221").first()
    assert s.victime_id == awa.id and s.partage_ecole and s.etablissement_id == awa.etablissement_id


def test_purge_dossiers_clos(app):
    from datetime import timedelta

    from app.models import utcnow
    from app.services import purger_dossiers_clos

    s = Signalement.query.first()
    s.statut, s.clos_le = "clos", utcnow() - timedelta(days=400)
    db.session.commit()
    assert purger_dossiers_clos(365) == 1
    assert db.session.get(Signalement, s.id) is None
