"""Administration : statistiques, comptes, référentiels, contenus, audit, modèle."""
import os
import re
import unicodedata
from datetime import timedelta

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from ..extensions import db
from ..models import (
    CATEGORIES,
    ROLES,
    STATUTS,
    TYPES_STRUCTURE,
    URGENCES,
    Etablissement,
    JournalAudit,
    Ressource,
    Signalement,
    Structure,
    User,
    utcnow,
)
from ..security import log_action, role_required, safe_text, strong_enough, verify_audit_chain

bp = Blueprint("admin", __name__, url_prefix="/admin")


COURT = {"insultes": "Insultes", "menaces": "Menaces", "humiliation": "Humiliations", "rumeurs": "Rumeurs",
         "usurpation": "Faux compte", "contenu_intime": "Contenu intime", "chantage": "Chantage",
         "collectif": "En groupe", "exclusion": "Exclusion", "autre": "Autre"}


def _compte(colonne):
    return dict(db.session.query(colonne, func.count(Signalement.id)).group_by(colonne).all())


@bp.route("/")
@role_required("admin")
def tableau():
    total = Signalement.query.count()
    par_cat = _compte(Signalement.categorie)
    par_statut = _compte(Signalement.statut)
    par_urgence = _compte(Signalement.urgence)
    par_plateforme = _compte(Signalement.plateforme)
    par_declarant = _compte(Signalement.declarant_type)

    # Signalements des 8 dernières semaines
    lundi = (utcnow() - timedelta(days=utcnow().weekday())).replace(hour=0, minute=0, second=0)
    debuts = [lundi - timedelta(weeks=k) for k in range(7, -1, -1)]
    semaines = {d.strftime("%d/%m"): 0 for d in debuts}
    for (d,) in db.session.query(Signalement.cree_le).filter(Signalement.cree_le >= debuts[0]).all():
        cle = (d - timedelta(days=d.weekday())).strftime("%d/%m")
        if cle in semaines:
            semaines[cle] += 1

    clos = Signalement.query.filter(Signalement.statut == "clos", Signalement.clos_le.isnot(None)).all()
    delai_moyen = round(sum((s.clos_le - s.cree_le).total_seconds() for s in clos) / len(clos) / 86400, 1) if clos else None

    return render_template(
        "admin/tableau.html",
        total=total,
        par_cat={COURT.get(k, CATEGORIES.get(k, k)): v for k, v in sorted(par_cat.items(), key=lambda x: -x[1])},
        par_statut={STATUTS.get(k, k): v for k, v in par_statut.items()},
        par_urgence={URGENCES.get(k, k): par_urgence.get(k, 0) for k in URGENCES},
        par_plateforme={(k or "Non précisé"): v for k, v in par_plateforme.items()},
        par_declarant=par_declarant,
        semaines=semaines,
        delai_moyen=delai_moyen,
        nb_utilisateurs=dict(db.session.query(User.role, func.count(User.id)).group_by(User.role).all()),
        en_attente=User.query.filter_by(actif=False).count(),
    )


# --------------------------------------------------------------------------
# Utilisateurs
# --------------------------------------------------------------------------
@bp.route("/utilisateurs", methods=["GET", "POST"])
@role_required("admin")
def utilisateurs():
    if request.method == "POST":
        f = request.form
        role = f.get("role")
        pseudo = (f.get("pseudonyme") or "").strip()
        erreurs = []
        if role not in ("acteur", "ecole", "admin"):
            erreurs.append("Rôle invalide.")
        if not pseudo or User.query.filter_by(pseudonyme=pseudo).first():
            erreurs.append("Pseudonyme vide ou déjà pris.")
        if not strong_enough(f.get("mot_de_passe") or ""):
            erreurs.append("Mot de passe trop faible.")
        email = (f.get("email") or "").strip().lower() or None
        if email and User.query.filter_by(email=email).first():
            erreurs.append("E-mail déjà utilisé.")
        if erreurs:
            for e in erreurs:
                flash(e, "danger")
        else:
            u = User(
                pseudonyme=pseudo,
                role=role,
                email=email,
                nom_affiche=safe_text(f.get("nom_affiche"), 120) or None,
                etablissement_id=f.get("etablissement_id", type=int) if role == "ecole" else None,
                structure_id=f.get("structure_id", type=int) if role == "acteur" else None,
            )
            u.set_password(f["mot_de_passe"])
            db.session.add(u)
            db.session.commit()
            log_action("compte_cree_admin", "utilisateur", u.id, role)
            flash(f"Compte {pseudo} créé.", "success")
        return redirect(url_for("admin.utilisateurs"))

    role = request.args.get("role")
    q = User.query
    if role in ROLES:
        q = q.filter_by(role=role)
    if request.args.get("attente") == "1":
        q = q.filter_by(actif=False)
    return render_template(
        "admin/utilisateurs.html",
        utilisateurs=q.order_by(User.actif.asc(), User.cree_le.desc()).all(),
        etablissements=Etablissement.query.order_by(Etablissement.nom).all(),
        structures=Structure.query.order_by(Structure.nom).all(),
        role=role,
    )


@bp.route("/utilisateurs/<int:uid>/basculer", methods=["POST"])
@role_required("admin")
def basculer_utilisateur(uid):
    u = db.session.get(User, uid) or abort(404)
    if u.id == current_user.id:
        flash("Tu ne peux pas désactiver ton propre compte.", "warning")
    else:
        u.actif = not u.actif
        u.verrouille_jusqua = None
        db.session.commit()
        log_action("compte_active" if u.actif else "compte_desactive", "utilisateur", u.id)
        flash(f"Compte {u.pseudonyme} {'activé' if u.actif else 'désactivé'}.", "success")
    return redirect(request.referrer or url_for("admin.utilisateurs"))


# --------------------------------------------------------------------------
# Référentiels : établissements et structures
# --------------------------------------------------------------------------
@bp.route("/etablissements", methods=["GET", "POST"])
@role_required("admin")
def etablissements():
    if request.method == "POST":
        nom = safe_text(request.form.get("nom"), 150)
        if nom:
            e = Etablissement(nom=nom, type=safe_text(request.form.get("type"), 40), commune=safe_text(request.form.get("commune"), 80),
                              region=safe_text(request.form.get("region"), 60))
            db.session.add(e)
            db.session.commit()
            log_action("etablissement_cree", "etablissement", e.id, nom)
            flash("Établissement ajouté.", "success")
        return redirect(url_for("admin.etablissements"))
    return render_template("admin/etablissements.html", etablissements=Etablissement.query.order_by(Etablissement.region, Etablissement.nom).all())


@bp.route("/structures", methods=["GET", "POST"])
@role_required("admin")
def structures():
    if request.method == "POST":
        sid = request.form.get("id", type=int)
        st = db.session.get(Structure, sid) if sid else Structure()
        if st is None:
            abort(404)
        st.nom = safe_text(request.form.get("nom"), 150)
        st.type = request.form.get("type") if request.form.get("type") in TYPES_STRUCTURE else "ong"
        st.telephone = safe_text(request.form.get("telephone"), 40)
        st.adresse = safe_text(request.form.get("adresse"), 200)
        st.region = safe_text(request.form.get("region"), 60)
        st.description = safe_text(request.form.get("description"), 1000)
        st.urgence = request.form.get("urgence") == "1"
        st.actif = request.form.get("actif") == "1"
        if not st.nom:
            flash("Le nom est obligatoire.", "danger")
            return redirect(url_for("admin.structures"))
        if not sid:
            db.session.add(st)
        db.session.commit()
        log_action("structure_enregistree", "structure", st.id, st.nom)
        flash("Structure enregistrée.", "success")
        return redirect(url_for("admin.structures"))
    edition = db.session.get(Structure, request.args.get("edit", type=int) or 0)
    return render_template("admin/structures.html", structures=Structure.query.order_by(Structure.type, Structure.nom).all(), edition=edition)


# --------------------------------------------------------------------------
# Ressources de prévention
# --------------------------------------------------------------------------
def _slugify(texte):
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:150] or "ressource"


@bp.route("/ressources", methods=["GET", "POST"])
@role_required("admin")
def ressources():
    if request.method == "POST":
        rid = request.form.get("id", type=int)
        r = db.session.get(Ressource, rid) if rid else Ressource()
        if r is None:
            abort(404)
        r.titre = safe_text(request.form.get("titre"), 160)
        r.resume = safe_text(request.form.get("resume"), 300)
        r.contenu = safe_text(request.form.get("contenu"), 20000)
        r.public = request.form.get("public") if request.form.get("public") in ("mineur", "parent", "ecole", "tous") else "tous"
        r.langue = request.form.get("langue") if request.form.get("langue") in ("fr", "wo") else "fr"
        r.ordre = request.form.get("ordre", type=int) or 0
        r.publie = request.form.get("publie") == "1"
        if not r.titre or not r.contenu:
            flash("Titre et contenu obligatoires.", "danger")
            return redirect(url_for("admin.ressources"))
        if not rid:
            base = _slugify(r.titre)
            slug, i = base, 2
            while Ressource.query.filter_by(slug=slug).first():
                slug, i = f"{base}-{i}", i + 1
            r.slug = slug
            db.session.add(r)
        db.session.commit()
        log_action("ressource_enregistree", "ressource", r.id, r.titre)
        flash("Ressource enregistrée.", "success")
        return redirect(url_for("admin.ressources"))
    edition = db.session.get(Ressource, request.args.get("edit", type=int) or 0)
    return render_template("admin/ressources.html", ressources=Ressource.query.order_by(Ressource.ordre).all(), edition=edition)


# --------------------------------------------------------------------------
# Journal d'audit
# --------------------------------------------------------------------------
@bp.route("/journal")
@role_required("admin")
def journal():
    q = JournalAudit.query
    action = request.args.get("action")
    if action:
        q = q.filter_by(action=action)
    page = request.args.get("page", 1, type=int)
    pagination = q.order_by(JournalAudit.id.desc()).paginate(page=page, per_page=50, error_out=False)
    actions = [a for (a,) in db.session.query(JournalAudit.action).distinct().order_by(JournalAudit.action).all()]
    ok, bad = verify_audit_chain()
    return render_template("admin/journal.html", pagination=pagination, actions=actions, action=action, chaine_ok=ok, entree_alteree=bad)


# --------------------------------------------------------------------------
# Modèle de détection
# --------------------------------------------------------------------------
@bp.route("/modele", methods=["GET", "POST"])
@role_required("admin")
def modele():
    from ..detection.detecteur import reinitialiser
    from ..detection.entrainement import CORPUS_DEFAUT, charger_corpus, entrainer, evaluer

    rapport_md = None
    chemin_rapport = os.path.join(os.path.dirname(current_app.root_path), "docs", "evaluation_detection.md")
    if request.method == "POST":
        if request.form.get("action") == "entrainer":
            _, n = entrainer(CORPUS_DEFAUT, current_app.config["MODEL_PATH"])
            reinitialiser()
            log_action("modele_entraine", details=f"{n} messages")
            flash(f"Modèle entraîné sur {n} messages.", "success")
        elif request.form.get("action") == "evaluer":
            _, _, rapport_md = evaluer(CORPUS_DEFAUT, chemin_rapport)
            log_action("modele_evalue")
            flash("Évaluation terminée. Rapport enregistré dans docs/evaluation_detection.md.", "success")
    elif os.path.exists(chemin_rapport):
        with open(chemin_rapport, encoding="utf-8") as fh:
            rapport_md = fh.read()
    return render_template(
        "admin/modele.html",
        modele_present=os.path.exists(current_app.config["MODEL_PATH"]),
        taille_corpus=len(charger_corpus(CORPUS_DEFAUT)),
        rapport_md=rapport_md,
    )
