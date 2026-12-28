"""Espace du mineur."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..extensions import db
from ..models import LienParental, Ressource, Signalement
from ..security import log_action, random_code, role_required

bp = Blueprint("mineur", __name__, url_prefix="/mineur")


@bp.route("/")
@role_required("mineur")
def tableau():
    dossiers = (
        Signalement.query.filter((Signalement.victime_id == current_user.id) | (Signalement.declarant_id == current_user.id))
        .order_by(Signalement.cree_le.desc())
        .all()
    )
    liens = LienParental.query.filter_by(mineur_id=current_user.id, actif=True).all()
    ressources = (
        Ressource.query.filter_by(publie=True)
        .filter(Ressource.public.in_(["mineur", "tous"]))
        .order_by(Ressource.ordre)
        .all()
    )
    return render_template("mineur/tableau.html", dossiers=dossiers, liens=liens, ressources=ressources)


@bp.route("/code-liaison", methods=["POST"])
@role_required("mineur")
def nouveau_code():
    current_user.code_liaison = random_code(8)
    db.session.commit()
    log_action("code_liaison_regenere", "utilisateur", current_user.id)
    flash("Nouveau code créé. L'ancien ne fonctionne plus.", "success")
    return redirect(url_for("mineur.tableau"))


@bp.route("/parents/<int:lien_id>/retirer", methods=["POST"])
@role_required("mineur")
def retirer_parent(lien_id):
    lien = LienParental.query.filter_by(id=lien_id, mineur_id=current_user.id).first_or_404()
    lien.actif = False
    current_user.code_liaison = random_code(8)  # l'ancien code ne doit plus permettre de se relier
    db.session.commit()
    log_action("lien_parental_retire", "lien", lien.id)
    flash("Ce parent n'a plus accès à tes dossiers.", "info")
    return redirect(url_for("mineur.tableau"))


@bp.route("/langue", methods=["POST"])
@role_required("mineur")
def langue():
    return redirect(url_for("public.langue", code=request.form.get("langue", "fr")))
