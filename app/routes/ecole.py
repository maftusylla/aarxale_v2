"""Espace des établissements scolaires."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from ..extensions import db
from ..models import ActionSensibilisation, Ressource, Signalement
from ..security import log_action, role_required, safe_text

bp = Blueprint("ecole", __name__, url_prefix="/ecole")


@bp.route("/")
@role_required("ecole")
def tableau():
    etab_id = current_user.etablissement_id
    dossiers = (
        Signalement.query.filter(
            (Signalement.declarant_id == current_user.id)
            | ((Signalement.etablissement_id == etab_id) & Signalement.partage_ecole.is_(True))
        )
        .order_by(Signalement.cree_le.desc())
        .all()
    )
    # Statistiques agrégées (aucune donnée individuelle) sur tous les dossiers de l'établissement
    stats = dict(
        db.session.query(Signalement.categorie, func.count(Signalement.id))
        .filter(Signalement.etablissement_id == etab_id)
        .group_by(Signalement.categorie)
        .all()
    )
    actions = ActionSensibilisation.query.filter_by(etablissement_id=etab_id).order_by(ActionSensibilisation.date.desc()).all()
    ressources = Ressource.query.filter_by(publie=True).filter(Ressource.public.in_(["ecole", "tous"])).order_by(Ressource.ordre).all()
    return render_template("ecole/tableau.html", dossiers=dossiers, stats=stats, actions=actions, ressources=ressources)


@bp.route("/sensibilisation", methods=["POST"])
@role_required("ecole")
def ajouter_action():
    titre = safe_text(request.form.get("titre"), 160)
    if not titre:
        flash("Le titre est obligatoire.", "danger")
        return redirect(url_for("ecole.tableau"))
    try:
        d = date.fromisoformat(request.form.get("date")) if request.form.get("date") else date.today()
    except ValueError:
        d = date.today()
    a = ActionSensibilisation(
        etablissement_id=current_user.etablissement_id,
        titre=titre,
        date=d,
        participants=request.form.get("participants", type=int),
        description=safe_text(request.form.get("description"), 2000),
        cree_par_id=current_user.id,
    )
    db.session.add(a)
    db.session.commit()
    log_action("sensibilisation_ajoutee", "action", a.id, titre)
    flash("Action de sensibilisation enregistrée.", "success")
    return redirect(url_for("ecole.tableau"))
