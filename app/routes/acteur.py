"""Espace des acteurs habilités : file de traitement, analyse, suivi, orientation."""
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user
from sqlalchemy import case

from ..detection import get_detecteur
from ..extensions import db
from ..models import CATEGORIES, STATUTS, URGENCES, Preuve, Signalement, Structure
from ..security import log_action, mime_de, refuser, role_required, safe_text
from ..services import (
    ajouter_suivi,
    analyser_dossier,
    changer_statut,
    lire_preuve,
    orienter,
    suggerer_structures,
    verifier_integrite_preuve,
)

bp = Blueprint("acteur", __name__, url_prefix="/acteur")

PAR_PAGE = 12

SECTIONS = {"synthese": "Synthèse", "preuves": "Preuves", "detection": "Détection",
            "echanges": "Échanges", "traitement": "Traitement"}
# Page sur laquelle revenir après chaque action
SECTION_ACTION = {"note": "echanges", "message": "echanges", "reanalyser": "detection",
                  "statut": "traitement", "urgence": "traitement", "orienter": "traitement"}

ORDRE_URGENCE = case(
    {"critique": 0, "elevee": 1, "moyenne": 2, "faible": 3}, value=Signalement.urgence, else_=4
)


@bp.route("/")
@role_required("acteur", "admin")
def file():
    q = Signalement.query
    f = {k: request.args.get(k, "").strip() for k in ("statut", "urgence", "categorie", "mes", "libre", "q")}
    if f["statut"] in STATUTS:
        q = q.filter_by(statut=f["statut"])
    elif f["statut"] != "tous":
        q = q.filter(Signalement.statut != "clos")
    if f["urgence"] in URGENCES:
        q = q.filter_by(urgence=f["urgence"])
    if f["categorie"] in CATEGORIES:
        q = q.filter_by(categorie=f["categorie"])
    if f["mes"] == "1":
        q = q.filter_by(acteur_id=current_user.id)
    elif f["libre"] == "1":
        q = q.filter(Signalement.acteur_id.is_(None))
    if f["q"]:
        q = q.filter(Signalement.reference.ilike(f"%{f['q'][:30]}%"))
    page = q.order_by(ORDRE_URGENCE, Signalement.cree_le.asc()).paginate(
        page=request.args.get("page", 1, type=int), per_page=PAR_PAGE, error_out=False
    )
    # Filtres actifs (affichés en puces, chacune retire son propre filtre)
    libelles = {
        "statut": lambda v: "Tous les statuts" if v == "tous" else STATUTS.get(v),
        "urgence": lambda v: f"Urgence : {URGENCES.get(v)}",
        "categorie": CATEGORIES.get,
        "mes": lambda v: "Mes dossiers",
        "libre": lambda v: "Non assignés",
        "q": lambda v: f"« {v} »",
    }
    actifs = [(k, libelles[k](v)) for k, v in f.items() if v and libelles[k](v)]
    args = {k: v for k, v in f.items() if v}
    compteurs = {
        "nouveaux": Signalement.query.filter_by(statut="nouveau").count(),
        "critiques": Signalement.query.filter(Signalement.urgence == "critique", Signalement.statut != "clos").count(),
        "mes": Signalement.query.filter(Signalement.acteur_id == current_user.id, Signalement.statut != "clos").count(),
        "non_assignes": Signalement.query.filter(Signalement.acteur_id.is_(None), Signalement.statut != "clos").count(),
    }
    return render_template("acteur/file.html", dossiers=page.items, page=page, f=f, args=args,
                           actifs=actifs, compteurs=compteurs)


def _charger(reference):
    return Signalement.query.filter_by(reference=reference).first_or_404()


def _url_dossier(reference, section):
    if section == "synthese":
        return url_for("acteur.dossier", reference=reference)
    return url_for("acteur.dossier", reference=reference, section=section)


@bp.route("/dossier/<reference>", methods=["GET", "POST"])
@bp.route("/dossier/<reference>/<any(preuves, detection, echanges, traitement):section>", methods=["GET", "POST"])
@role_required("acteur", "admin")
def dossier(reference, section="synthese"):
    s = _charger(reference)
    refus = False
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "prendre":
                s.acteur_id = current_user.id
                if s.statut == "nouveau":
                    changer_statut(s, "en_analyse", current_user, "Ton dossier est pris en charge par un acteur habilité.")
                else:
                    log_action("dossier_assigne", "signalement", s.id, s.reference, commit=False)
                    db.session.commit()
                flash("Dossier pris en charge.", "success")
            elif action == "statut":
                changer_statut(s, request.form.get("statut"), current_user, request.form.get("commentaire"))
                flash("Statut mis à jour.", "success")
            elif action == "note":
                ajouter_suivi(s, request.form.get("contenu"), current_user, "note", False, "note_interne")
                flash("Note interne ajoutée (invisible pour le déclarant).", "success")
            elif action == "message":
                ajouter_suivi(s, request.form.get("contenu"), current_user, "message", True)
                flash("Message envoyé au déclarant.", "success")
            elif action == "orienter":
                st = db.session.get(Structure, request.form.get("structure_id", type=int) or 0)
                if not st:
                    raise ValueError("Choisis une structure.")
                orienter(s, st, current_user, request.form.get("message"))
                flash(f"Dossier orienté vers {st.nom}.", "success")
            elif action == "urgence":
                niveau = request.form.get("urgence")
                if niveau not in URGENCES:
                    raise ValueError("Niveau inconnu.")
                ancien = s.urgence
                s.urgence = niveau
                s.urgence_manuelle = True
                ajouter_suivi(s, f"Urgence réévaluée manuellement : {URGENCES[ancien]} → {URGENCES[niveau]}.",
                              current_user, "note", False, "urgence_modifiee")
                flash("Niveau d'urgence modifié.", "success")
            elif action == "reanalyser":
                analyser_dossier(s)
                log_action("dossier_reanalyse", "signalement", s.id, s.reference)
                flash("Analyse relancée.", "info")
            else:
                abort(400)
        except ValueError as e:
            champ = {"statut": "statut", "note": "contenu", "message": "contenu",
                     "orienter": "structure_id", "urgence": "urgence"}.get(action, "action")
            refuser({champ: str(e)})
            refus, section = True, SECTION_ACTION.get(action, section)
        else:
            return redirect(_url_dossier(s.reference, SECTION_ACTION.get(action, section)))

    log_action("dossier_consulte", "signalement", s.id, f"{s.reference} {section}")
    integrite = {p.id: verifier_integrite_preuve(p) for p in s.preuves}
    return render_template(
        f"acteur/dossier/{section}.html",
        s=s,
        section=section,
        SECTIONS=SECTIONS,
        url_section=lambda cle: _url_dossier(s.reference, cle),
        det=s.detection,
        suggestions=suggerer_structures(s),
        structures=Structure.query.filter_by(actif=True).order_by(Structure.type, Structure.nom).all(),
        integrite=integrite,
        alteres=[p for p in s.preuves if not integrite[p.id]],
    ), 400 if refus else 200


@bp.route("/preuve/<int:preuve_id>")
@role_required("acteur", "admin")
def preuve(preuve_id):
    p = db.session.get(Preuve, preuve_id) or abort(404)
    if p.type != "fichier":
        abort(404)
    flux, integre = lire_preuve(p)
    log_action("preuve_consultee", "preuve", p.id, f"{p.signalement.reference} integre={integre}")
    if not integre:
        flash("ATTENTION : l'empreinte de ce fichier ne correspond plus à celle enregistrée au dépôt.", "danger")
    telecharger = request.args.get("telecharger") == "1"
    mime = mime_de(p.nom_original)
    resp = send_file(flux, mimetype=mime, as_attachment=telecharger or mime == "application/octet-stream",
                     download_name=p.nom_original)
    if mime != "application/pdf":  # le lecteur PDF du navigateur ne fonctionne pas en bac à sable
        resp.headers["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; media-src 'self'; sandbox"
    return resp


@bp.route("/dossier/<reference>/rapport")
@role_required("acteur", "admin")
def rapport(reference):
    s = _charger(reference)
    log_action("rapport_genere", "signalement", s.id, s.reference)
    integrite = {p.id: verifier_integrite_preuve(p) for p in s.preuves}
    return render_template("acteur/rapport.html", s=s, det=s.detection, integrite=integrite)


@bp.route("/analyse", methods=["GET", "POST"])
@role_required("acteur", "admin")
def analyse():
    """Outil de test de la détection (texte non enregistré)."""
    resultat, texte, statut = None, "", 200
    if request.method == "POST":
        texte = safe_text(request.form.get("texte"), 3000)
        if texte:
            resultat = get_detecteur().analyser(texte)
        else:
            refuser({"texte": "Écris ou colle un message à analyser."})
            statut = 400
    return render_template("acteur/analyse.html", resultat=resultat, texte=texte, modele=get_detecteur().modele_disponible), statut
