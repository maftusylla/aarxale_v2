"""Espace des parents et représentants légaux."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..extensions import db
from ..models import LienParental, Ressource, Signalement, User
from ..security import log_action, role_required, trop_de_demandes

bp = Blueprint("parent", __name__, url_prefix="/parent")


@bp.route("/")
@role_required("parent")
def tableau():
    enfants = current_user.enfants()
    ids = [e.id for e in enfants]
    partages = (
        Signalement.query.filter(Signalement.victime_id.in_(ids), Signalement.partage_parents.is_(True))
        .order_by(Signalement.cree_le.desc())
        .all()
        if ids
        else []
    )
    mes_signalements = Signalement.query.filter_by(declarant_id=current_user.id).order_by(Signalement.cree_le.desc()).all()
    vus = {s.id for s in mes_signalements}
    partages = [s for s in partages if s.id not in vus]
    nb_non_partages = (
        Signalement.query.filter(Signalement.victime_id.in_(ids), Signalement.partage_parents.is_(False)).count() if ids else 0
    )
    ressources = Ressource.query.filter_by(publie=True).filter(Ressource.public.in_(["parent", "tous"])).order_by(Ressource.ordre).all()
    return render_template(
        "parent/tableau.html",
        enfants=enfants,
        partages=partages,
        mes_signalements=mes_signalements,
        nb_non_partages=nb_non_partages,
        ressources=ressources,
    )


@bp.route("/lier", methods=["POST"])
@role_required("parent")
def lier():
    if trop_de_demandes("liaison", 10, 600, identite=str(current_user.id)):
        flash("Trop d'essais. Réessaie dans quelques minutes.", "danger")
        return redirect(url_for("parent.tableau"))
    code = (request.form.get("code") or "").strip().upper()
    mineur = User.query.filter_by(code_liaison=code, role="mineur").first() if code else None
    if not mineur:
        flash("Code invalide. Demande à ton enfant le code affiché dans son espace.", "danger")
        return redirect(url_for("parent.tableau"))
    lien = LienParental.query.filter_by(parent_id=current_user.id, mineur_id=mineur.id).first()
    if lien:
        lien.actif = True
    else:
        db.session.add(LienParental(parent_id=current_user.id, mineur_id=mineur.id))
    db.session.commit()
    log_action("lien_parental_cree", "utilisateur", mineur.id)
    flash(f"Compte lié : {mineur.pseudonyme}. Vous verrez les dossiers qu'il ou elle choisit de partager.", "success")
    return redirect(url_for("parent.tableau"))
