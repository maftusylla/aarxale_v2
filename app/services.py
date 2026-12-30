"""Logique métier : création des signalements, évaluation de l'urgence,
gestion des preuves, suivi des dossiers.

Les vues restent minces ; les règles de gestion (chap. 4.6) sont ici.
"""
import io
import json
import os
import unicodedata
import uuid
from datetime import date, datetime, timedelta

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from .detection import get_detecteur
from .extensions import db
from .i18n import t
from .models import (
    AUTEUR_TYPES,
    CATEGORIES,
    FREQUENCES,
    PLATEFORMES,
    STATUTS,
    TRANCHES_AGE,
    Etablissement,
    Preuve,
    Signalement,
    Structure,
    Suivi,
    utcnow,
)
from .security import (
    allowed_file,
    decrypt_bytes,
    encrypt_bytes,
    log_action,
    mime_de,
    new_reference,
    random_code,
    safe_text,
    sha256_bytes,
)

# --------------------------------------------------------------------------
# Évaluation du niveau d'urgence (règles explicables)
# --------------------------------------------------------------------------
POIDS_CATEGORIE = {
    "chantage": 30,
    "contenu_intime": 30,
    "menaces": 25,
    "usurpation": 15,
    "collectif": 15,
    "humiliation": 10,
    "rumeurs": 10,
    "exclusion": 5,
    "insultes": 5,
    "autre": 5,
}


def evaluer_urgence(s: Signalement, detection: dict):
    """Retourne (niveau, score, motifs). Barème documenté dans le mémoire (4.4)."""
    score, motifs = 0, []

    def ajoute(points, motif):
        nonlocal score
        score += points
        motifs.append(f"+{points} {motif}")

    if s.danger_immediat:
        ajoute(50, "danger immédiat déclaré")
    if s.contenu_intime:
        ajoute(35, "contenu intime diffusé ou menacé de l'être")
    ajoute(POIDS_CATEGORIE.get(s.categorie, 5), f"catégorie « {CATEGORIES.get(s.categorie, s.categorie)} »")
    if s.auteur_type in ("adulte_inconnu", "adulte_connu"):
        ajoute(15, "auteur adulte")
    if s.frequence == "continu":
        ajoute(15, "faits quasi quotidiens")
    elif s.frequence == "plusieurs":
        ajoute(8, "faits répétés")
    if detection.get("critique"):
        ajoute(25, "détection : menace, chantage ou incitation")
    elif detection.get("niveau") == "abusif":
        ajoute(15, "détection : contenu probablement abusif")
    elif detection.get("niveau") == "a_verifier":
        ajoute(5, "détection : contenu à vérifier")
    if s.victime_tranche_age in ("moins de 10 ans", "10-12 ans"):
        ajoute(5, "victime de moins de 13 ans")

    if s.danger_immediat or score >= 70:
        niveau = "critique"
    elif score >= 45:
        niveau = "elevee"
    elif score >= 20:
        niveau = "moyenne"
    else:
        niveau = "faible"
    return niveau, score, motifs


def suggerer_structures(s: Signalement):
    """Orientation suggérée selon la situation (l'acteur décide)."""
    types = ["ecoute"]
    if s.categorie in ("chantage", "contenu_intime", "menaces", "usurpation") or s.auteur_type in (
        "adulte_inconnu",
        "adulte_connu",
    ):
        types = ["police", "ecoute", "justice"]
    if s.contenu_intime or s.categorie in ("contenu_intime", "usurpation"):
        types.append("numerique")
    if s.urgence in ("elevee", "critique") or s.frequence == "continu":
        types.append("sante")
    types.append("social")
    vus, res = set(), []
    for t in types:
        for st in Structure.query.filter_by(type=t, actif=True).order_by(Structure.nom).all():
            if st.id not in vus:
                vus.add(st.id)
                res.append(st)
    return res


# --------------------------------------------------------------------------
# Formulaire de signalement
# --------------------------------------------------------------------------
DATE_FAITS_MIN = date(2000, 1, 1)


def cle_nom(nom):
    """Nom comparable : sans accents, casse, ponctuation ni espaces superflus."""
    brut = unicodedata.normalize("NFKD", nom or "").casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in brut if not unicodedata.combining(c)).split())


def lire_etablissement(form, erreurs):
    """Établissement choisi dans la liste, ou nom saisi librement. Retourne (id, nom_libre)."""
    choix = form.get("etablissement_id", "")
    if choix.isdecimal():
        e = db.session.get(Etablissement, int(choix))
        return (e.id if e else None), None
    nom = " ".join(safe_text(form.get("etablissement_libre"), 150).split())
    if not nom:
        if choix == "autre":
            erreurs["etablissement_libre"] = t("err_etab_nom")
        return None, None
    if len(cle_nom(nom)) < 2:
        erreurs["etablissement_libre"] = t("err_etab_nom")
        return None, nom
    # Si le nom saisi est déjà dans la liste, on rattache le dossier à cet établissement.
    for e in Etablissement.query.all():
        if cle_nom(e.nom) == cle_nom(nom):
            return e.id, None
    return None, nom


def lire_formulaire_signalement(form):
    """Valide et normalise les champs. Retourne (donnees, erreurs par nom de champ)."""
    erreurs = {}
    etablissement_id, etablissement_libre = lire_etablissement(form, erreurs)
    d = {
        "categorie": form.get("categorie", ""),
        "plateforme": form.get("plateforme", ""),
        "description": safe_text(form.get("description"), 5000),
        "frequence": form.get("frequence", ""),
        "auteur_type": form.get("auteur_type", "inconnu"),
        "danger_immediat": form.get("danger_immediat") == "1",
        "contenu_intime": form.get("contenu_intime") == "1",
        "victime_tranche_age": form.get("victime_tranche_age") or None,
        "partage_parents": form.get("partage_parents") == "1",
        "partage_ecole": form.get("partage_ecole") == "1",
        "etablissement_id": etablissement_id,
        "etablissement_libre": etablissement_libre,
        "messages_colles": safe_text(form.get("messages_colles"), 5000),
        "date_faits": None,
    }
    if d["categorie"] not in CATEGORIES:
        erreurs["categorie"] = t("err_categorie")
    if d["plateforme"] and d["plateforme"] not in PLATEFORMES:
        erreurs["plateforme"] = t("err_choix")
    if d["frequence"] and d["frequence"] not in FREQUENCES:
        erreurs["frequence"] = t("err_choix")
    if d["auteur_type"] not in AUTEUR_TYPES:
        d["auteur_type"] = "inconnu"
    if d["victime_tranche_age"] and d["victime_tranche_age"] not in TRANCHES_AGE:
        d["victime_tranche_age"] = None
    if len(" ".join(d["description"].split())) < 10:
        erreurs["description"] = t("err_description")
    brute = form.get("date_faits")
    if brute:
        try:
            d["date_faits"] = date.fromisoformat(brute)
            if d["date_faits"] > date.today():
                erreurs["date_faits"] = t("err_date_future")
            elif d["date_faits"] < DATE_FAITS_MIN:
                erreurs["date_faits"] = t("err_date_ancienne")
        except ValueError:
            erreurs["date_faits"] = t("err_date_invalide")
    return d, erreurs


def creer_signalement(d, declarant=None, declarant_type="victime", victime=None):
    """Crée le dossier, lance la détection et évalue l'urgence.

    Retourne (signalement, code_suivi_en_clair_ou_None).
    """
    etablissement_id, etablissement_libre = d.get("etablissement_id"), d.get("etablissement_libre")
    if victime and not etablissement_id and not etablissement_libre:
        etablissement_id, etablissement_libre = victime.etablissement_id, victime.etablissement_libre
    s = Signalement(
        reference=new_reference(),
        declarant_id=declarant.id if declarant else None,
        victime_id=victime.id if victime else None,
        declarant_type=declarant_type,
        categorie=d["categorie"],
        plateforme=d["plateforme"] or None,
        description=d["description"],
        date_faits=d["date_faits"],
        frequence=d["frequence"] or None,
        auteur_type=d["auteur_type"],
        danger_immediat=d["danger_immediat"],
        contenu_intime=d["contenu_intime"] or d["categorie"] == "contenu_intime",
        victime_tranche_age=d["victime_tranche_age"] or (victime.tranche_age if victime else None),
        etablissement_id=etablissement_id,
        etablissement_libre=etablissement_libre,
        partage_parents=d["partage_parents"],
        partage_ecole=d["partage_ecole"],
    )
    while Signalement.query.filter_by(reference=s.reference).first():
        s.reference = new_reference()

    code = None
    if declarant is None:
        code = random_code(8)
        s.code_suivi_hash = generate_password_hash(code)

    db.session.add(s)
    db.session.flush()

    if d.get("messages_colles"):
        _ajouter_preuve_texte(s, d["messages_colles"], declarant, "Messages copiés lors du signalement")

    analyser_dossier(s, commit=False)
    db.session.add(
        Suivi(
            signalement_id=s.id,
            type="systeme",
            contenu="Ton signalement a bien été reçu. Un acteur habilité va l'examiner. "
            "Tu peux ajouter des preuves et suivre ton dossier ici.",
            visible_declarant=True,
        )
    )
    log_action("signalement_cree", "signalement", s.id, f"{s.reference} urgence={s.urgence}", user=declarant, commit=False)
    db.session.commit()
    return s, code


def analyser_dossier(s: Signalement, commit=True):
    """(Ré)applique la détection sur la description et les preuves texte, puis l'urgence."""
    det = get_detecteur()
    textes = [s.description] + [p.texte for p in s.preuves if p.type == "texte" and p.texte]
    resultat = det.analyser("\n".join(textes))
    # Score par preuve texte (utile à l'acteur)
    for p in s.preuves:
        if p.type == "texte" and p.texte:
            p.score_detection = det.analyser(p.texte)["score"]
    niveau, score, motifs = evaluer_urgence(s, resultat)
    resultat["motifs_urgence"] = motifs
    s.score_detection = resultat["score"]
    s.detection_json = json.dumps(resultat, ensure_ascii=False)
    if not s.urgence_manuelle:
        s.urgence = niveau
    s.score_urgence = score
    if commit:
        db.session.commit()
    return resultat


def tenter_acces_suivi(reference, code):
    """Contrôle l'accès au suivi anonyme et compte les échecs par référence.

    Retourne (dossier, etat) avec etat dans « ok », « invalide » ou « bloque ».
    Le compteur est conservé en base : vider les cookies ne le remet pas à zéro.
    """
    cfg = current_app.config
    s = Signalement.query.filter_by(reference=(reference or "").strip().upper()).first()
    if s is None:
        return None, "invalide"
    if s.suivi_bloque_jusqua and s.suivi_bloque_jusqua > utcnow():
        return None, "bloque"
    if s.code_suivi_hash and check_password_hash(s.code_suivi_hash, (code or "").strip().upper()):
        s.essais_suivi, s.suivi_bloque_jusqua = 0, None
        db.session.commit()
        return s, "ok"
    s.essais_suivi = (s.essais_suivi or 0) + 1
    if s.essais_suivi >= cfg["MAX_TRACKING_ATTEMPTS"]:
        s.suivi_bloque_jusqua = utcnow() + timedelta(minutes=cfg["TRACKING_LOCKOUT_MINUTES"])
        s.essais_suivi = 0
        log_action("suivi_bloque", "signalement", s.id, s.reference, commit=False)
    db.session.commit()
    return None, "invalide"


# --------------------------------------------------------------------------
# Preuves
# --------------------------------------------------------------------------
def _dossier_preuves():
    chemin = current_app.config["EVIDENCE_DIR"]
    os.makedirs(chemin, exist_ok=True)
    return chemin


def ajouter_preuve_fichier(s: Signalement, fichier, auteur=None, commentaire=None):
    """Chiffre et stocke le fichier ; l'empreinte SHA-256 porte sur l'original."""
    if not fichier or not fichier.filename:
        raise ValueError("Aucun fichier.")
    if not allowed_file(fichier.filename):
        raise ValueError("Type de fichier non accepté (images, PDF, texte, audio, vidéo).")
    contenu = fichier.read()
    if not contenu:
        raise ValueError("Fichier vide.")
    nom_stocke, contenu_chiffre = uuid.uuid4().hex + ".bin", encrypt_bytes(contenu)
    if current_app.config["EVIDENCE_STORAGE"] == "disk":
        with open(os.path.join(_dossier_preuves(), nom_stocke), "wb") as f:
            f.write(contenu_chiffre)
        contenu_chiffre = None  # en mode « db », le contenu chiffré est conservé dans la base
    p = Preuve(
        contenu_chiffre=contenu_chiffre,
        signalement_id=s.id,
        type="fichier",
        nom_original=secure_filename(fichier.filename) or "preuve",
        fichier_stocke=nom_stocke,
        mime=mime_de(fichier.filename),
        taille=len(contenu),
        sha256=sha256_bytes(contenu),
        commentaire=safe_text(commentaire, 500) or None,
        deposee_par_id=auteur.id if auteur else None,
    )
    s.preuves.append(p)
    db.session.flush()
    log_action("preuve_ajoutee", "preuve", p.id, f"{s.reference} sha256={p.sha256[:16]}…", user=auteur, commit=False)
    db.session.commit()
    return p


def _ajouter_preuve_texte(s, texte, auteur, commentaire=None):
    p = Preuve(
        signalement_id=s.id,
        type="texte",
        texte=texte,
        sha256=sha256_bytes(texte.encode("utf-8")),
        commentaire=commentaire,
        deposee_par_id=auteur.id if auteur else None,
    )
    s.preuves.append(p)
    db.session.flush()
    return p


def ajouter_preuve_texte(s, texte, auteur=None, commentaire=None):
    texte = safe_text(texte, 5000)
    if len(texte) < 2:
        raise ValueError("Texte vide.")
    p = _ajouter_preuve_texte(s, texte, auteur, safe_text(commentaire, 500) or None)
    log_action("preuve_ajoutee", "preuve", p.id, f"{s.reference} (texte)", user=auteur, commit=False)
    analyser_dossier(s, commit=False)
    db.session.commit()
    return p


def lire_preuve(p: Preuve):
    """Déchiffre et vérifie l'intégrité. Retourne (bytes, integre: bool)."""
    if p.contenu_chiffre is not None:
        contenu = decrypt_bytes(bytes(p.contenu_chiffre))
    else:
        with open(os.path.join(_dossier_preuves(), p.fichier_stocke), "rb") as f:
            contenu = decrypt_bytes(f.read())
    return io.BytesIO(contenu), sha256_bytes(contenu) == p.sha256


def verifier_integrite_preuve(p: Preuve):
    if p.type == "texte":
        return sha256_bytes((p.texte or "").encode("utf-8")) == p.sha256
    try:
        _, ok = lire_preuve(p)
        return ok
    except Exception:
        return False


# --------------------------------------------------------------------------
# Suivi
# --------------------------------------------------------------------------
def ajouter_suivi(s, contenu, auteur=None, type_="message", visible=True, action="message_ajoute"):
    contenu = safe_text(contenu, 3000)
    if not contenu:
        raise ValueError("Message vide.")
    db.session.add(Suivi(signalement_id=s.id, auteur_id=auteur.id if auteur else None, type=type_, contenu=contenu, visible_declarant=visible))
    s.maj_le = utcnow()
    log_action(action, "signalement", s.id, s.reference, user=auteur, commit=False)
    db.session.commit()


def changer_statut(s, statut, auteur, commentaire=None):
    if statut not in STATUTS:
        raise ValueError("Statut inconnu.")
    ancien = s.statut
    s.statut = statut
    s.clos_le = utcnow() if statut == "clos" else None
    texte = f"Statut : {STATUTS[ancien]} → {STATUTS[statut]}."
    if commentaire:
        texte += " " + safe_text(commentaire, 1000)
    db.session.add(Suivi(signalement_id=s.id, auteur_id=auteur.id, type="statut", contenu=texte, visible_declarant=True))
    log_action("statut_modifie", "signalement", s.id, f"{s.reference} {ancien}->{statut}", user=auteur, commit=False)
    db.session.commit()


def orienter(s, structure: Structure, auteur, message=None):
    s.structure_id = structure.id
    s.statut = "oriente"
    texte = f"Orientation vers : {structure.nom}"
    if structure.telephone:
        texte += f" (tél. {structure.telephone})"
    texte += "."
    if message:
        texte += " " + safe_text(message, 1000)
    db.session.add(Suivi(signalement_id=s.id, auteur_id=auteur.id, type="orientation", contenu=texte, visible_declarant=True))
    log_action("dossier_oriente", "signalement", s.id, f"{s.reference} -> {structure.nom}", user=auteur, commit=False)
    db.session.commit()


def purger_dossiers_clos(jours):
    """Supprime les dossiers clôturés depuis plus de N jours (durée de conservation)."""
    from datetime import timedelta

    limite = utcnow() - timedelta(days=jours)
    anciens = Signalement.query.filter(Signalement.statut == "clos", Signalement.clos_le < limite).all()
    for s in anciens:
        for p in s.preuves:
            if p.fichier_stocke:
                chemin = os.path.join(_dossier_preuves(), p.fichier_stocke)
                if os.path.exists(chemin):
                    os.remove(chemin)
        log_action("dossier_purge", "signalement", s.id, s.reference, user=None, commit=False)
        db.session.delete(s)
    db.session.commit()
    return len(anciens)
