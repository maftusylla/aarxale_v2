"""AarXale — plateforme de prévention, de signalement et de suivi du
cyberharcèlement visant les mineurs au Sénégal (prototype de mémoire).

« Aar xale » signifie « protéger l'enfant » en wolof.
"""
import os
from datetime import date

from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFError

from config import CLE_PAR_DEFAUT, Config

from .extensions import csrf, db, login_manager
from .security import init_crypto


def create_app(config_class=Config):
    app = Flask(__name__, instance_path=os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance"))
    app.config.from_object(config_class)
    _verifier_configuration(app)
    if app.config.get("TRUST_PROXY"):
        # Derrière un reverse proxy (Caddy, Nginx, Render) : schéma https et IP réelle.
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=app.config.get("PROXY_HOPS", 1), x_proto=1, x_host=1)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    init_crypto(app)

    from .routes import acteur, admin, auth, dossiers, ecole, mineur, parent, public

    app.register_blueprint(public.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(dossiers.bp)
    app.register_blueprint(mineur.bp)
    app.register_blueprint(parent.bp)
    app.register_blueprint(ecole.bp)
    app.register_blueprint(acteur.bp)
    app.register_blueprint(admin.bp)

    _template_helpers(app)
    _securite_http(app)
    _erreurs(app)

    from .cli import register_cli

    register_cli(app)

    with app.app_context():
        db.create_all()
        _completer_schema()
    return app


def _completer_schema():
    """create_all ne modifie pas une table existante : ajoute les colonnes apparues depuis."""
    from sqlalchemy import inspect, text

    for table in ("utilisateurs", "signalements"):
        if "etablissement_libre" not in {c["name"] for c in inspect(db.engine).get_columns(table)}:
            with db.engine.begin() as connexion:
                connexion.execute(text(f"ALTER TABLE {table} ADD COLUMN etablissement_libre TEXT"))


def _verifier_configuration(app):
    """Refuse de démarrer en production avec la clé secrète de développement."""
    if app.config.get("APP_ENV") == "production" and app.config["SECRET_KEY"] == CLE_PAR_DEFAUT:
        raise RuntimeError("SECRET_KEY doit être définie (valeur aléatoire) lorsque APP_ENV=production.")
    if app.config.get("APP_ENV") == "production" and not app.config.get("FERNET_KEY"):
        # Sans clé fournie, elle serait générée sur un disque éphémère : les données chiffrées deviendraient illisibles.
        raise RuntimeError("FERNET_KEY doit être définie lorsque APP_ENV=production.")


def _template_helpers(app):
    from . import models
    from .i18n import LANGUES, langue_courante, t, tl

    @app.context_processor
    def injecter():
        return {
            "t": t,
            "aujourdhui": date.today().isoformat(),
            "tl": tl,
            "LANGUES": LANGUES,
            "langue_courante": langue_courante,
            "CATEGORIES": models.CATEGORIES,
            "PLATEFORMES": models.PLATEFORMES,
            "FREQUENCES": models.FREQUENCES,
            "AUTEUR_TYPES": models.AUTEUR_TYPES,
            "STATUTS": models.STATUTS,
            "URGENCES": models.URGENCES,
            "TRANCHES_AGE": models.TRANCHES_AGE,
            "ROLES": models.ROLES,
            "TYPES_STRUCTURE": models.TYPES_STRUCTURE,
            "DECLARANTS": models.DECLARANTS,
        }

    @app.template_filter("dt")
    def format_dt(v, avec_heure=True):
        if not v:
            return "Non précisé"
        return v.strftime("%d/%m/%Y %H:%M" if avec_heure else "%d/%m/%Y")

    @app.template_filter("taille")
    def format_taille(n):
        if not n:
            return "Non précisé"
        for unite in ("o", "Ko", "Mo"):
            if n < 1024:
                return f"{n:.0f} {unite}"
            n /= 1024
        return f"{n:.1f} Go"

    from .filters import markdown_simple, texte_riche

    app.add_template_filter(texte_riche, "texte_riche")
    app.add_template_filter(markdown_simple, "markdown")

    # NB : la session n'est rendue « permanente » (expiration 30 min) qu'à la connexion
    # (routes/auth.py). La modifier à chaque requête réécrivait le cookie sur les requêtes
    # parallèles (favicon, fichiers statiques) et pouvait effacer le jeton CSRF.


def _securite_http(app):
    @app.after_request
    def entetes(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        # same-origin : le Referer reste interne au site (requis par le contrôle CSRF en HTTPS), rien n'est envoyé à l'extérieur
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        resp.headers.setdefault(
            "Content-Security-Policy",
            # Toutes les ressources sont servies localement (fonctionne hors ligne)
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; "
            "script-src 'self'; font-src 'self'; media-src 'self' blob:; connect-src 'self'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'self'",
        )
        if app.config.get("APP_ENV") == "production":
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        # Pages dynamiques : pas de cache navigateur (appareil souvent partagé en famille)
        if request.endpoint != "static":
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp


def _erreurs(app):
    from .i18n import t

    def page(code, cle):
        return render_template("erreur.html", code=code, message=t(cle)), code

    def requete_refusee(e):
        return page(400, "err_csrf" if isinstance(e, CSRFError) else "err_400")

    app.register_error_handler(400, requete_refusee)
    app.register_error_handler(405, lambda e: page(405, "err_400"))
    app.register_error_handler(403, lambda e: page(403, "err_403"))
    app.register_error_handler(404, lambda e: page(404, "err_404"))
    app.register_error_handler(413, lambda e: page(413, "err_413"))

    @app.errorhandler(500)
    def erreur_interne(e):
        from .extensions import db

        db.session.rollback()
        return page(500, "err_500")
