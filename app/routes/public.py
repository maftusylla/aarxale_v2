"""Espace public : accueil, prévention, urgence, signalement anonyme et suivi."""
import re
import time

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user

from ..i18n import LANGUES, t
from ..models import Etablissement, Ressource, Signalement, Structure
from ..security import refuser, retour_sur, trop_de_demandes
from ..services import (
    ajouter_preuve_fichier,
    ajouter_preuve_texte,
    ajouter_suivi,
    creer_signalement,
    lire_formulaire_signalement,
    tenter_acces_suivi,
)

bp = Blueprint("public", __name__)


def espace_utilisateur():
    if not current_user.is_authenticated:
        return url_for("public.index")
    return url_for(
        {
            "mineur": "mineur.tableau",
            "parent": "parent.tableau",
            "ecole": "ecole.tableau",
            "acteur": "acteur.file",
            "admin": "admin.tableau",
        }[current_user.role]
    )


@bp.app_context_processor
def ctx():
    return {"espace_utilisateur": espace_utilisateur}


@bp.route("/sante")
def sante():
    """Sonde de disponibilité (hébergeur, surveillance) : ni session ni base de données,
    pour garder le service éveillé sans maintenir la base ouverte en permanence."""
    return {"statut": "ok"}


@bp.route("/")
def index():
    from ..i18n import langue_courante

    langue = langue_courante()
    ressources = Ressource.query.filter_by(publie=True).filter(Ressource.public.in_(["mineur", "tous"])).all()
    # Les fiches dans la langue choisie d'abord
    ressources = sorted(ressources, key=lambda r: (r.langue != langue, r.ordre))[:3]
    return render_template("public/index.html", ressources=ressources)


@bp.route("/langue/<code>")
def langue(code):
    if code in LANGUES:
        session["langue"] = code
        if current_user.is_authenticated:
            from ..extensions import db

            current_user.langue = code
            db.session.commit()
    return redirect(retour_sur(url_for("public.index")))


@bp.route("/urgence")
def urgence():
    structures = Structure.query.filter_by(urgence=True, actif=True).all()
    return render_template("public/urgence.html", structures=structures)


@bp.route("/prevention")
def prevention():
    public = request.args.get("pour")
    q = Ressource.query.filter_by(publie=True)
    if public in ("mineur", "parent", "ecole"):
        q = q.filter(Ressource.public.in_([public, "tous"]))
    return render_template("public/prevention.html", ressources=q.order_by(Ressource.ordre).all(), pour=public)


@bp.route("/prevention/<slug>")
def ressource(slug):
    r = Ressource.query.filter_by(slug=slug, publie=True).first_or_404()
    return render_template("public/ressource.html", r=r)


@bp.route("/confidentialite")
def confidentialite():
    return render_template("public/confidentialite.html")


# --------------------------------------------------------------------------
# Signalement anonyme
# --------------------------------------------------------------------------
@bp.route("/signaler", methods=["GET", "POST"])
def signaler():
    if current_user.is_authenticated and current_user.role in ("mineur", "parent", "ecole"):
        return redirect(url_for("dossiers.nouveau"))
    etablissements = Etablissement.query.order_by(Etablissement.nom).all()
    if request.method == "POST":
        if trop_de_demandes("signalement", 60, 3600):
            flash("Trop de signalements envoyés depuis ce réseau. Si tu es en danger, appelle le 116 ou le 17.", "danger")
            return render_template("public/signaler.html", form=request.form, etablissements=etablissements), 429
        d, erreurs = lire_formulaire_signalement(request.form)
        if erreurs:
            for e in erreurs.values():
                flash(e, "danger")
            return render_template("public/signaler.html", form=request.form, erreurs=erreurs,
                                   etablissements=etablissements), 400
        declarant_type = request.form.get("declarant_type", "victime")
        if declarant_type not in ("victime", "parent", "temoin"):
            declarant_type = "victime"
        s, code = creer_signalement(d, declarant=None, declarant_type=declarant_type)
        for f in request.files.getlist("preuves"):
            if f and f.filename:
                try:
                    ajouter_preuve_fichier(s, f)
                except ValueError as e:
                    flash(f"{f.filename} : {e}", "warning")
        session["dernier_signalement"] = {"reference": s.reference, "code": code, "urgence": s.urgence}
        return redirect(url_for("public.confirmation"))
    return render_template("public/signaler.html", form={}, etablissements=etablissements)


@bp.route("/signaler/confirmation")
def confirmation():
    info = session.pop("dernier_signalement", None)
    if not info:
        return redirect(url_for("public.index"))
    structures = Structure.query.filter_by(urgence=True, actif=True).all() if info["urgence"] in ("elevee", "critique") else []
    return render_template("public/confirmation.html", info=info, structures=structures)


@bp.route("/suivi", methods=["GET", "POST"])
def suivi():
    if request.method == "POST":
        if trop_de_demandes("suivi", 30, 600):
            flash("Trop d'essais depuis ce réseau. Réessaie dans quelques minutes.", "danger")
            return render_template("public/suivi_acces.html"), 429
        erreurs = {}
        if not re.fullmatch(r"AX-\d{4}-[A-Z0-9]{6}", (request.form.get("reference") or "").strip().upper()):
            erreurs["reference"] = t("err_reference")
        if not re.fullmatch(r"[A-Z0-9]{8}", (request.form.get("code") or "").strip().upper()):
            erreurs["code"] = t("err_code")
        if erreurs:
            refuser(erreurs)
            return render_template("public/suivi_acces.html"), 400
        s, etat = tenter_acces_suivi(request.form.get("reference"), request.form.get("code"))
        if etat == "bloque":
            flash("Trop d'essais pour cette référence. Réessaie dans quelques minutes.", "danger")
            return render_template("public/suivi_acces.html"), 429
        if not s:
            refuser({"code": "Référence ou code incorrect."})
            return render_template("public/suivi_acces.html"), 400
        session["suivi_anonyme"] = s.id
        session["suivi_vu_le"] = time.time()
        return redirect(url_for("public.suivi_dossier"))
    return render_template("public/suivi_acces.html")


def _dossier_anonyme():
    sid = session.get("suivi_anonyme")
    if not sid:
        return None
    # Appareil souvent partagé : l'accès anonyme expire après 30 minutes sans activité.
    duree = current_app.config["PERMANENT_SESSION_LIFETIME"].total_seconds()
    if time.time() - session.get("suivi_vu_le", 0) > duree:
        session.pop("suivi_anonyme", None)
        return None
    session["suivi_vu_le"] = time.time()
    from ..extensions import db

    return db.session.get(Signalement, sid)


def _url_suivi(section):
    if section == "suivi":
        return url_for("public.suivi_dossier")
    return url_for("public.suivi_dossier", section=section)


@bp.route("/suivi/dossier", methods=["GET", "POST"])
@bp.route("/suivi/dossier/<any(preuves, recit):section>", methods=["GET", "POST"])
def suivi_dossier(section="suivi"):
    s = _dossier_anonyme()
    if not s:
        return redirect(url_for("public.suivi"))
    if request.method == "POST":
        action = request.form.get("action")
        if s.statut == "clos" and action in ("message", "preuve_fichier", "preuve_texte"):
            flash(t("dossier_clos"), "warning")
            return redirect(_url_suivi(section))
        try:
            if action == "message":
                ajouter_suivi(s, request.form.get("contenu"), None, "message", True)
                flash("Message envoyé.", "success")
            elif action == "preuve_fichier":
                ajouter_preuve_fichier(s, request.files.get("fichier"), None, request.form.get("commentaire"))
                flash("Preuve ajoutée et chiffrée.", "success")
            elif action == "preuve_texte":
                ajouter_preuve_texte(s, request.form.get("texte"), None, request.form.get("commentaire"))
                flash("Messages ajoutés.", "success")
            else:
                abort(400)
        except ValueError as e:
            section = "suivi" if action == "message" else "preuves"
            refuser({{"message": "contenu", "preuve_fichier": "fichier", "preuve_texte": "texte"}[action]: str(e)})
            return render_template(f"dossiers/vue/{section}.html", s=s, anonyme=True, section=section,
                                   url_section=_url_suivi), 400
        return redirect(_url_suivi("suivi" if action == "message" else "preuves"))
    return render_template(f"dossiers/vue/{section}.html", s=s, anonyme=True, section=section, url_section=_url_suivi)


@bp.route("/suivi/fermer")
def suivi_fermer():
    session.pop("suivi_anonyme", None)
    return redirect(url_for("public.index"))
