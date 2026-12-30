"""Espace des établissements scolaires."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from ..extensions import db
from ..models import ActionSensibilisation, Ressource, Signalement
from ..security import log_action, refuser, role_required, safe_text

bp = Blueprint("ecole", __name__, url_prefix="/ecole")


@bp.route("/")
@role_required("ecole")
def tableau():
    etab_id = current_user.etablissement_id
    visibles = Signalement.declarant_id == current_user.id
    if etab_id:  # sans établissement, « == None » ramènerait tous les dossiers non rattachés
        visibles = visibles | ((Signalement.etablissement_id == etab_id) & Signalement.partage_ecole.is_(True))
    dossiers = (
        Signalement.query.filter(visibles)
        .order_by(Signalement.cree_le.desc())
        .all()
    )
    # Statistiques agrégées (aucune donnée individuelle) sur tous les dossiers de l'établissement
    stats = dict(
        db.session.query(Signalement.categorie, func.count(Signalement.id))
        .filter(Signalement.etablissement_id == etab_id, Signalement.etablissement_id.isnot(None))
        .group_by(Signalement.categorie)
        .all()
    )
    actions = (ActionSensibilisation.query.filter_by(etablissement_id=etab_id)
               .order_by(ActionSensibilisation.date.desc())
               .paginate(page=request.args.get("page", 1, type=int), per_page=12, error_out=False))
    ressources = Ressource.query.filter_by(publie=True).filter(Ressource.public.in_(["ecole", "tous"])).order_by(Ressource.ordre).all()
    return render_template("ecole/tableau.html", dossiers=dossiers, stats=stats, actions=actions, ressources=ressources)


@bp.route("/sensibilisation", methods=["GET", "POST"])
@role_required("ecole")
def ajouter_action():
    if not current_user.etablissement_id:
        flash("Aucun établissement n'est rattaché à ce compte.", "warning")
        return redirect(url_for("ecole.tableau"))
    if request.method == "GET":
        return render_template("ecole/action_form.html")
    titre = safe_text(request.form.get("titre"), 160)
    erreurs = {}
    if not titre:
        erreurs["titre"] = "Le titre est obligatoire."
    d = date.today()
    if request.form.get("date"):
        try:
            d = date.fromisoformat(request.form["date"])
            if d.year < 2000 or d.year > date.today().year + 2:
                erreurs["date"] = "Vérifie l'année de cette date."
        except ValueError:
            erreurs["date"] = "Date invalide."
    participants = None
    saisi = (request.form.get("participants") or "").strip()
    if saisi:
        if saisi.isdecimal() and int(saisi) <= 100000:
            participants = int(saisi)
        else:
            erreurs["participants"] = "Entre un nombre entier entre 0 et 100 000."
    if erreurs:
        refuser(erreurs)
        return render_template("ecole/action_form.html"), 400
    a = ActionSensibilisation(
        etablissement_id=current_user.etablissement_id,
        titre=titre,
        date=d,
        participants=participants,
        description=safe_text(request.form.get("description"), 2000),
        cree_par_id=current_user.id,
    )
    db.session.add(a)
    db.session.commit()
    log_action("sensibilisation_ajoutee", "action", a.id, titre)
    flash("Action de sensibilisation enregistrée.", "success")
    return redirect(url_for("ecole.tableau"))
