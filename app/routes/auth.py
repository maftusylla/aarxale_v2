"""Authentification : connexion avec verrouillage, inscription, mot de passe."""
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..i18n import t
from ..models import TRANCHES_AGE, Etablissement, User, utcnow
from ..security import email_valide, log_action, pseudo_valide, random_code, refuser, safe_text, strong_enough, trop_de_demandes
from ..services import lire_etablissement
from .public import espace_utilisateur

bp = Blueprint("auth", __name__)

# Comparaison factice : la réponse met le même temps que le compte existe ou non.
_HASH_FACTICE = generate_password_hash("compte-inexistant")


@bp.route("/connexion", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(espace_utilisateur())
    if request.method == "POST":
        if trop_de_demandes("connexion", 30, 600):
            flash("Trop d'essais depuis cet appareil. Réessaie dans quelques minutes.", "danger")
            return render_template("auth/login.html"), 429
        ident = (request.form.get("identifiant") or "").strip()
        pwd = request.form.get("mot_de_passe") or ""
        manquants = {}
        if not ident:
            manquants["identifiant"] = t("err_obligatoire")
        if not pwd.strip():
            manquants["mot_de_passe"] = t("err_obligatoire")
        if manquants:
            refuser(manquants)
            return render_template("auth/login.html"), 401
        user = User.query.filter((User.pseudonyme == ident) | (User.email == ident.lower())).first()
        cfg = current_app.config
        if user and user.est_verrouille:
            flash("Compte temporairement verrouillé après plusieurs échecs. Réessaie dans quelques minutes.", "danger")
            return render_template("auth/login.html"), 429
        if not user:
            check_password_hash(_HASH_FACTICE, pwd)
        if not user or not user.check_password(pwd):
            if user:
                user.enregistrer_echec(cfg["MAX_LOGIN_ATTEMPTS"], cfg["LOCKOUT_MINUTES"])
                db.session.commit()
                log_action("connexion_echec", "utilisateur", user.id, user=user)
            refuser({"mot_de_passe": "Identifiant ou mot de passe incorrect."})
            return render_template("auth/login.html"), 401
        if not user.actif:
            flash("Ton compte n'est pas encore activé par un administrateur.", "warning")
            return render_template("auth/login.html"), 403
        user.tentatives_echouees = 0
        user.verrouille_jusqua = None
        user.derniere_connexion = utcnow()
        db.session.commit()
        session.clear()  # évite la fixation de session
        session.permanent = True  # expiration après PERMANENT_SESSION_LIFETIME
        login_user(user)
        session["langue"] = user.langue or "fr"
        log_action("connexion", "utilisateur", user.id)
        return redirect(espace_utilisateur())
    return render_template("auth/login.html")


@bp.route("/deconnexion")
@login_required
def logout():
    log_action("deconnexion", "utilisateur", current_user.id)
    logout_user()
    session.clear()
    flash("Tu es déconnecté(e).", "info")
    return redirect(url_for("public.index"))


@bp.route("/inscription", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(espace_utilisateur())
    etablissements = Etablissement.query.order_by(Etablissement.nom).all()
    if request.method == "POST":
        if trop_de_demandes("inscription", 20, 3600):
            flash("Trop d'inscriptions depuis cet appareil. Réessaie plus tard.", "danger")
            return render_template("auth/register.html", form={}, etablissements=etablissements), 429
        f = request.form
        role = f.get("role", "mineur")
        pseudo = (f.get("pseudonyme") or "").strip()
        pwd = f.get("mot_de_passe") or ""
        erreurs = {}
        if role not in ("mineur", "parent", "ecole", "acteur"):
            erreurs["role"] = "Type de compte invalide."
        if not pseudo_valide(pseudo):
            erreurs["pseudonyme"] = t("err_pseudo")
        elif User.query.filter_by(pseudonyme=pseudo).first():
            erreurs["pseudonyme"] = "Ce pseudonyme est déjà pris."
        if not strong_enough(pwd):
            erreurs["mot_de_passe"] = t("err_mdp")
        if pwd != f.get("confirmation"):
            erreurs["confirmation"] = t("err_identique")
        email = (f.get("email") or "").strip().lower() or None
        if role != "mineur":
            if not email:
                erreurs["email"] = "L'adresse e-mail est obligatoire pour ce type de compte."
            elif not email_valide(email):
                erreurs["email"] = t("err_email")
            elif User.query.filter_by(email=email).first():
                erreurs["email"] = "Cette adresse e-mail est déjà utilisée."
        if role == "mineur" and f.get("tranche_age") not in TRANCHES_AGE:
            erreurs["tranche_age"] = "Indique ta tranche d'âge."
        etablissement_id = etablissement_libre = None
        if role in ("mineur", "ecole"):
            etablissement_id, etablissement_libre = lire_etablissement(f, erreurs)
        if role == "ecole" and not (etablissement_id or etablissement_libre) and "etablissement_libre" not in erreurs:
            erreurs["etablissement_id"] = "Choisis ton établissement ou écris son nom."
        if f.get("accepte") != "1":
            erreurs["accepte"] = "Tu dois accepter les règles de confidentialité."
        if erreurs:
            refuser(erreurs)
            return render_template("auth/register.html", form=f, etablissements=etablissements), 400

        u = User(
            pseudonyme=pseudo,
            role=role,
            email=email if role != "mineur" else None,  # minimisation : pas d'e-mail pour les mineurs
            nom_affiche=(safe_text(f.get("nom_affiche"), 120) or None) if role != "mineur" else None,
            tranche_age=f.get("tranche_age") if role == "mineur" else None,
            etablissement_id=etablissement_id,
            etablissement_libre=etablissement_libre,
            langue=session.get("langue", "fr"),
            actif=role in ("mineur", "parent"),  # écoles et acteurs : validation par l'admin
            code_liaison=random_code(8) if role == "mineur" else None,
        )
        u.set_password(pwd)
        db.session.add(u)
        db.session.commit()
        log_action("inscription", "utilisateur", u.id, role, user=u)
        if u.actif:
            langue = session.get("langue", "fr")
            session.clear()  # évite la fixation de session
            session["langue"] = langue
            session.permanent = True
            login_user(u)
            flash("Compte créé. Bienvenue !", "success")
            return redirect(espace_utilisateur())
        flash("Compte créé. Il sera activé après vérification par un administrateur.", "info")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form={}, etablissements=etablissements)


@bp.route("/mot-de-passe", methods=["GET", "POST"])
@login_required
def password():
    if request.method == "POST":
        nouveau = request.form.get("nouveau") or ""
        erreurs = {}
        if not current_user.check_password(request.form.get("actuel") or ""):
            erreurs["actuel"] = "Mot de passe actuel incorrect."
        if not strong_enough(nouveau):
            erreurs["nouveau"] = t("err_mdp")
        if nouveau != request.form.get("confirmation"):
            erreurs["confirmation"] = t("err_identique")
        if erreurs:
            refuser(erreurs)
            return render_template("auth/password.html"), 400
        current_user.set_password(nouveau)
        db.session.commit()
        login_user(current_user._get_current_object())  # garde cette session, ferme les autres
        log_action("mot_de_passe_modifie", "utilisateur", current_user.id)
        flash("Mot de passe modifié. Les autres appareils ont été déconnectés.", "success")
        return redirect(espace_utilisateur())
    return render_template("auth/password.html")
