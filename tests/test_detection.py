from app.detection import analyse_lexicale, get_detecteur, normaliser


def test_normalisation_wolof_et_variantes():
    assert normaliser("Ñépp di la reeee !!!") == "nepp di la ree"
    assert normaliser("T'es NUL 😂") == "t es nul"
    assert normaliser("1d10t") == "idiot"


def test_lexique_detecte_menace_wolof():
    r = analyse_lexicale("Dinaa la dor ellegi")
    assert "menace" in r["categories"]
    assert r["poids_critique"] >= 0.8


def test_lexique_respecte_les_frontieres_de_mots():
    # « dof » ne doit pas être trouvé dans « dofus »
    assert analyse_lexicale("je joue à dofus")["termes"] == []


def test_detecteur_hybride(app):
    det = get_detecteur()
    assert det.modele_disponible
    abusif = det.analyser("Envoie moi des photos sinon je publie tout")
    assert abusif["niveau"] == "abusif" and abusif["critique"]
    neutre = det.analyser("Le prof a dit que l'exposé est pour lundi")
    assert neutre["niveau"] == "aucun"


def test_evaluation_produit_un_rapport(tmp_path):
    from app.detection.entrainement import evaluer

    resultats, cv, md = evaluer(rapport=str(tmp_path / "eval.md"))
    assert "Hybride (retenu)" in resultats
    assert 0 <= resultats["Hybride (retenu)"]["f1"] <= 1
    assert (tmp_path / "eval.md").exists()
    assert "Matrice de confusion" in md


def test_fusion_des_annotations(tmp_path):
    from app.detection.annotation import fusionner
    from app.detection.entrainement import charger_corpus

    entete = "texte;label;langue;categorie\n"
    existant = charger_corpus()[0]["texte"]
    (tmp_path / "a.csv").write_text(entete + f"message fictif un;1;fr;insulte\nmessage fictif deux;0;wo;neutre\n{existant};1;fr;insulte\n", "utf-8")
    (tmp_path / "b.csv").write_text(entete + f"message fictif un;1;fr;insulte\nmessage fictif deux;1;wo;insulte\n{existant};1;fr;insulte\n", "utf-8")
    bilan = fusionner(tmp_path / "a.csv", tmp_path / "b.csv", tmp_path / "elargi.csv")
    assert (bilan["ajouts"], bilan["desaccords"], bilan["doublons"]) == (1, 1, 1)
    assert len(charger_corpus(tmp_path / "elargi.csv")) == len(charger_corpus()) + 1
