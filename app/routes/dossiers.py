"""Dossiers côté déclarant (mineur, parent, établissement scolaire)."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..extensions import db
from ..i18n import t
from ..models import Etablissement, LienParental, Signalement, User
from ..security import log_action, refuser, role_required
from ..services import (
    ajouter_preuve_fichier,
    ajouter_preuve_texte,
    ajouter_suivi,
    creer_signalement,
    lire_formulaire_signalement,
)

bp = Blueprint("dossiers", __name__, url_prefix="/dossiers")
ROLES_DECLARANTS = ("mineur", "parent", "ecole")
ACTIONS_DEPOT = ("message", "preuve_fichier", "preuve_texte")
SECTION_ACTION = {"message": "suivi", "preuve_fichier": "preuves", "preuve_texte": "preuves", "partage": "recit"}


def _charger(reference):
    s = Signalement.query.filter_by(reference=reference).first_or_404()
    if not s.peut_voir(current_user):
        log_action("acces_refuse", "signalement", s.id, reference)
        abort(403)
    return s


@bp.route("/nouveau", methods=["GET", "POST"])
@role_required(*ROLES_DECLARANTS)
def nouveau():
    etablissements = Etablissement.query.order_by(Etablissement.nom).all()
    enfants = current_user.enfants() if current_user.role == "parent" else []
    if request.method == "POST":
        d, erreurs = lire_formulaire_signalement(request.form)
        victime = None
        declarant_type = {"mineur": "victime", "parent": "parent", "ecole": "ecole"}[current_user.role]
        if current_user.role == "mineur":
            victime = current_user
        elif current_user.role == "parent":
            enfant_id = request.form.get("enfant_id", type=int)
            if enfant_id:
                if not LienParental.query.filter_by(parent_id=current_user.id, mineur_id=enfant_id, actif=True).first():
                    abort(403)
                victime = db.session.get(User, enfant_id)
                d["partage_parents"] = True
        else:  # école
            d["etablissement_id"], d["etablissement_libre"] = current_user.etablissement_id, None
            erreurs.pop("etablissement_libre", None)
            d["partage_ecole"] = True
        if erreurs:
            for e in erreurs.values():
                flash(e, "danger")
            return render_template("dossiers/nouveau.html", form=request.form, erreurs=erreurs,
                                   etablissements=etablissements, enfants=enfants), 400
        s, _ = creer_signalement(d, declarant=current_user, declarant_type=declarant_type, victime=victime)
        for f in request.files.getlist("preuves"):
            if f and f.filename:
                try:
                    ajouter_preuve_fichier(s, f, current_user)
                except ValueError as e:
                    flash(f"{f.filename} : {e}", "warning")
        flash(f"Signalement {s.reference} envoyé. Tu peux suivre son traitement ici.", "success")
        if s.urgence in ("elevee", "critique"):
            flash("Ta situation semble urgente. Si tu es en danger maintenant, appelle le 116 (gratuit) ou le 17.", "danger")
        return redirect(url_for("dossiers.voir", reference=s.reference))
    return render_template("dossiers/nouveau.html", form={}, etablissements=etablissements, enfants=enfants)


def _url_dossier(reference, section):
    if section == "suivi":
        return url_for("dossiers.voir", reference=reference)
    return url_for("dossiers.voir", reference=reference, section=section)


@bp.route("/<reference>", methods=["GET", "POST"])
@bp.route("/<reference>/<any(preuves, recit):section>", methods=["GET", "POST"])
@role_required(*ROLES_DECLARANTS)
def voir(reference, section="suivi"):
    s = _charger(reference)
    peut_agir = current_user.id in (s.declarant_id, s.victime_id)
    if request.method == "POST":
        action = request.form.get("action")
        if action in ACTIONS_DEPOT and not peut_agir:  # dossier partagé : lecture seule
            log_action("acces_refuse", "signalement", s.id, s.reference)
            abort(403)
        if s.statut == "clos" and action in ACTIONS_DEPOT:
            flash(t("dossier_clos"), "warning")
            return redirect(_url_dossier(s.reference, section))
        try:
            if action == "message":
                ajouter_suivi(s, request.form.get("contenu"), current_user, "message", True)
                flash("Message envoyé.", "success")
            elif action == "preuve_fichier":
                ajouter_preuve_fichier(s, request.files.get("fichier"), current_user, request.form.get("commentaire"))
                flash("Preuve ajoutée et chiffrée.", "success")
            elif action == "preuve_texte":
                ajouter_preuve_texte(s, request.form.get("texte"), current_user, request.form.get("commentaire"))
                flash("Messages ajoutés au dossier.", "success")
            elif action == "partage" and peut_agir:
                s.partage_parents = request.form.get("partage_parents") == "1"
                s.partage_ecole = request.form.get("partage_ecole") == "1"
                log_action("partage_modifie", "signalement", s.id,
                           f"parents={s.partage_parents} ecole={s.partage_ecole}", commit=False)
                db.session.commit()
                flash("Préférences de partage enregistrées.", "success")
            else:
                abort(400)
        except ValueError as e:
            section = SECTION_ACTION[action]
            refuser({{"message": "contenu", "preuve_fichier": "fichier", "preuve_texte": "texte"}[action]: str(e)})
            return render_template(f"dossiers/vue/{section}.html", s=s, anonyme=False, peut_agir=peut_agir, section=section,
                                   url_section=lambda cle: _url_dossier(s.reference, cle)), 400
        return redirect(_url_dossier(s.reference, SECTION_ACTION[action]))
    log_action("dossier_consulte", "signalement", s.id, f"{s.reference} {section}")
    return render_template(f"dossiers/vue/{section}.html", s=s, anonyme=False, peut_agir=peut_agir, section=section,
                           url_section=lambda cle: _url_dossier(s.reference, cle))
