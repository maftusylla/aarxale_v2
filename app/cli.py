"""Commandes en ligne : flask --app run <commande>."""
import os

import click

from .extensions import db


def register_cli(app):
    @app.cli.command("init-db")
    @click.option("--reset", is_flag=True, help="Supprime toutes les tables avant de les recréer.")
    def init_db(reset):
        """Crée les tables."""
        if reset:
            db.drop_all()
        db.create_all()
        click.echo("Base initialisée.")

    @app.cli.command("seed")
    @click.option("--sans-dossiers", is_flag=True, help="Ne crée pas les signalements de démonstration.")
    def seed_cmd(sans_dossiers):
        """Charge les données de démonstration."""
        from .seed import MOT_DE_PASSE_DEMO, seed

        if seed(avec_dossiers=not sans_dossiers):
            click.echo(f"Données de démonstration chargées. Mot de passe de tous les comptes : {MOT_DE_PASSE_DEMO}")
        else:
            click.echo("Données déjà présentes : rien à faire (utilisez init-db --reset).")

    @app.cli.command("bootstrap")
    def bootstrap():
        """Démarrage d'un hébergement sans terminal : crée l'administrateur (ADMIN_PSEUDO / ADMIN_PASSWORD)
        et, si SEED_DEMO=1, charge les données de démonstration. Sans effet si déjà fait."""
        from .models import User

        pseudo, mdp = os.environ.get("ADMIN_PSEUDO"), os.environ.get("ADMIN_PASSWORD")
        if pseudo and mdp and not User.query.filter_by(pseudonyme=pseudo).first():
            u = User(pseudonyme=pseudo, role="admin", nom_affiche="Administrateur")
            u.set_password(mdp)
            db.session.add(u)
            db.session.commit()
            click.echo(f"Administrateur « {pseudo} » créé.")
        if os.environ.get("SEED_DEMO") == "1":
            from .seed import seed

            click.echo("Données de démonstration chargées." if seed() else "Démonstration déjà présente.")

    @app.cli.command("train")
    @click.option("--corpus", default=None, help="Chemin du corpus CSV (texte;label;langue;categorie).")
    def train(corpus):
        """Entraîne le modèle de détection sur tout le corpus."""
        from .detection.detecteur import reinitialiser
        from .detection.entrainement import CORPUS_DEFAUT, entrainer

        _, n = entrainer(corpus or CORPUS_DEFAUT, app.config["MODEL_PATH"])
        reinitialiser()
        click.echo(f"Modèle entraîné sur {n} messages -> {app.config['MODEL_PATH']}")

    @app.cli.command("evaluate")
    @click.option("--corpus", default=None)
    def evaluate(corpus):
        """Évalue la détection et écrit docs/evaluation_detection.md."""
        from .detection.entrainement import CORPUS_DEFAUT, evaluer

        sortie = os.path.join(os.path.dirname(app.root_path), "docs", "evaluation_detection.md")
        _, _, md = evaluer(corpus or CORPUS_DEFAUT, sortie)
        click.echo(md)
        click.echo(f"\nRapport écrit dans {sortie}")

    @app.cli.command("create-admin")
    @click.argument("pseudonyme")
    @click.password_option()
    def create_admin(pseudonyme, password):
        """Crée un compte administrateur."""
        from .models import User

        u = User(pseudonyme=pseudonyme, role="admin", nom_affiche="Administrateur")
        u.set_password(password)
        db.session.add(u)
        db.session.commit()
        click.echo(f"Administrateur « {pseudonyme} » créé.")

    @app.cli.command("purge")
    def purge():
        """Supprime les dossiers clôturés au-delà de la durée de conservation."""
        from .services import purger_dossiers_clos

        n = purger_dossiers_clos(app.config["RETENTION_DAYS"])
        click.echo(f"{n} dossier(s) supprimé(s).")

    @app.cli.command("verify-audit")
    def verify_audit():
        """Vérifie l'intégrité du journal d'audit chaîné."""
        from .security import verify_audit_chain

        ok, bad = verify_audit_chain()
        click.echo("Journal intègre." if ok else f"ALERTE : chaîne rompue à l'entrée n° {bad}.")
        if not ok:
            raise SystemExit(1)  # code de sortie non nul : fait échouer la tâche planifiée
