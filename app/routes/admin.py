"""Administration : statistiques, comptes, référentiels, contenus, audit, modèle."""
import os
import re
import unicodedata
from datetime import timedelta

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user
from sqlalchemy import func

from ..extensions import db
from ..services import cle_nom, lire_etablissement
from ..models import (
    CATEGORIES,
    PLATEFORMES,
    ROLES,
    STATUTS,
    TYPES_STRUCTURE,
    URGENCES,
    ActionSensibilisation,
    Etablissement,
    JournalAudit,
    Ressource,
    Signalement,
    Structure,
    User,
    utcnow,
)
from ..security import email_valide, log_action, pseudo_valide, refuser, retour_sur, role_required, telephone_valide, safe_text, strong_enough, verify_audit_chain

bp = Blueprint("admin", __name__, url_prefix="/admin")


COURT = {"insultes": "Insultes", "menaces": "Menaces", "humiliation": "Humiliations", "rumeurs": "Rumeurs",
         "usurpation": "Faux compte", "contenu_intime": "Contenu intime", "chantage": "Chantage",
         "collectif": "En groupe", "exclusion": "Exclusion", "autre": "Autre"}


# Couleurs des graphiques : attachées à l'entité, jamais à son rang (palette vérifiée daltonisme)
BLEU, ORANGE, AQUA, JAUNE, ROSE, VERT, VIOLET, ROUGE = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
BRUN, ARDOISE, GRIS = "#9a5b13", "#0e7490", "#8fa1a3"
COULEURS_CATEGORIE = {"insultes": BLEU, "menaces": ORANGE, "humiliation": AQUA, "rumeurs": JAUNE,
                      "usurpation": ROSE, "contenu_intime": VERT, "chantage": VIOLET, "collectif": ROUGE,
                      "exclusion": BRUN, "autre": GRIS}
COULEURS_PLATEFORME = dict(zip(PLATEFORMES, (VERT, ROSE, BLEU, VIOLET, JAUNE, AQUA, ORANGE, ROUGE, GRIS)))
COULEURS_STATUT = {"nouveau": BLEU, "en_analyse": VIOLET, "en_cours": ORANGE, "oriente": VERT, "clos": GRIS}
COULEURS_URGENCE = {"faible": GRIS, "moyenne": BLEU, "elevee": "#f2a600", "critique": "#dc3c3d"}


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

    categories = sorted(par_cat.items(), key=lambda x: -x[1])
    plateformes = sorted(par_plateforme.items(), key=lambda x: -x[1])
    statuts = [(k, par_statut.get(k, 0)) for k in STATUTS]  # tous, même à zéro

    return render_template(
        "admin/tableau.html",
        total=total,
        par_cat={COURT.get(k, CATEGORIES.get(k, k)): v for k, v in categories},
        par_statut={STATUTS[k]: v for k, v in statuts},
        par_urgence={URGENCES[k]: par_urgence.get(k, 0) for k in URGENCES},
        par_plateforme={(k or "Non précisé"): v for k, v in plateformes},
        couleurs={
            "categorie": [COULEURS_CATEGORIE.get(k, GRIS) for k, _ in categories],
            "plateforme": [COULEURS_PLATEFORME.get(k, ARDOISE) for k, _ in plateformes],
            "statut": [COULEURS_STATUT[k] for k, _ in statuts],
            "urgence": [COULEURS_URGENCE[k] for k in URGENCES],
        },
        par_declarant=par_declarant,
        semaines=semaines,
        delai_moyen=delai_moyen,
        nb_utilisateurs=dict(db.session.query(User.role, func.count(User.id)).group_by(User.role).all()),
        en_attente=User.query.filter_by(actif=False).count(),
    )


# --------------------------------------------------------------------------
# Utilisateurs : liste paginée, création et modification sur des pages dédiées
# --------------------------------------------------------------------------
PAR_PAGE = 12


def _page():
    return max(request.args.get("page", 1, type=int) or 1, 1)


@bp.route("/utilisateurs")
@role_required("admin")
def utilisateurs():
    role = request.args.get("role")
    q = User.query
    if role in ROLES:
        q = q.filter_by(role=role)
    if request.args.get("attente") == "1":
        q = q.filter_by(actif=False)
    recherche = (request.args.get("q") or "").strip()
    if recherche:
        q = q.filter(User.pseudonyme.ilike(f"%{recherche}%"))
    page = q.order_by(User.actif.asc(), User.cree_le.desc()).paginate(page=_page(), per_page=PAR_PAGE, error_out=False)
    args = {k: v for k, v in (("role", role), ("attente", request.args.get("attente")), ("q", recherche)) if v}
    return render_template("admin/utilisateurs.html", page=page, args=args, role=role, recherche=recherche)


def _liste_choix():
    return dict(
        etablissements=Etablissement.query.order_by(Etablissement.nom).all(),
        structures=Structure.query.order_by(Structure.nom).all(),
    )


@bp.route("/utilisateurs/nouveau", methods=["GET", "POST"])
@role_required("admin")
def utilisateur_nouveau():
    if request.method == "POST":
        f = request.form
        role = f.get("role")
        pseudo = (f.get("pseudonyme") or "").strip()
        erreurs = {}
        if role not in ("acteur", "ecole", "admin"):
            erreurs["role"] = "Rôle invalide."
        if not pseudo_valide(pseudo):
            erreurs["pseudonyme"] = "3 à 40 caractères : lettres, chiffres, . _ - (sans espace)."
        elif User.query.filter_by(pseudonyme=pseudo).first():
            erreurs["pseudonyme"] = "Ce pseudonyme est déjà pris."
        if not strong_enough(f.get("mot_de_passe") or ""):
            erreurs["mot_de_passe"] = "Au moins 8 caractères avec des lettres et des chiffres."
        email = (f.get("email") or "").strip().lower() or None
        if email and not email_valide(email):
            erreurs["email"] = "Adresse e-mail invalide."
        elif email and User.query.filter_by(email=email).first():
            erreurs["email"] = "Cette adresse e-mail est déjà utilisée."
        etablissement = db.session.get(Etablissement, f.get("etablissement_id", type=int) or 0)
        if role == "ecole" and not etablissement:
            erreurs["etablissement_id"] = "Choisis l'établissement du référent."
        structure = db.session.get(Structure, f.get("structure_id", type=int) or 0)
        if erreurs:
            refuser(erreurs)
            return render_template("admin/utilisateur_form.html", u=None, saisie=f, **_liste_choix()), 400
        u = User(
            pseudonyme=pseudo,
            role=role,
            email=email,
            nom_affiche=safe_text(f.get("nom_affiche"), 120) or None,
            etablissement_id=etablissement.id if role == "ecole" else None,
            structure_id=structure.id if role == "acteur" and structure else None,
        )
        u.set_password(f["mot_de_passe"])
        db.session.add(u)
        db.session.commit()
        log_action("compte_cree_admin", "utilisateur", u.id, role)
        flash(f"Compte {pseudo} créé.", "success")
        return redirect(url_for("admin.utilisateurs"))
    return render_template("admin/utilisateur_form.html", u=None, saisie={}, **_liste_choix())


@bp.route("/utilisateurs/<int:uid>/modifier", methods=["GET", "POST"])
@role_required("admin")
def utilisateur_modifier(uid):
    u = db.session.get(User, uid) or abort(404)
    if request.method == "POST":
        f = request.form
        email = (f.get("email") or "").strip().lower() or None
        nouveau_mdp = f.get("mot_de_passe") or ""
        erreurs = {}
        if email and not email_valide(email):
            erreurs["email"] = "Adresse e-mail invalide."
        elif email and User.query.filter(User.email == email, User.id != u.id).first():
            erreurs["email"] = "Cette adresse e-mail est déjà utilisée."
        if nouveau_mdp and not strong_enough(nouveau_mdp):
            erreurs["mot_de_passe"] = "Au moins 8 caractères avec des lettres et des chiffres."
        ajouter = u.role == "ecole" and u.etablissement_libre and f.get("ajouter_etablissement") == "1"
        etablissement = db.session.get(Etablissement, f.get("etablissement_id", type=int) or 0)
        if u.role == "ecole" and not etablissement and not ajouter:
            erreurs["etablissement_id"] = "Choisis l'établissement du référent."
        if erreurs:
            refuser(erreurs)
            return render_template("admin/utilisateur_form.html", u=u, saisie=f, **_liste_choix()), 400
        u.email = email
        u.nom_affiche = safe_text(f.get("nom_affiche"), 120) or None
        if u.role == "ecole":
            if ajouter:
                # Réutilise l'établissement s'il a été ajouté entre-temps
                eid, _ = lire_etablissement({"etablissement_libre": u.etablissement_libre}, {})
                if not eid:
                    nouvel = Etablissement(nom=u.etablissement_libre)
                    db.session.add(nouvel)
                    db.session.flush()
                    log_action("etablissement_cree", "etablissement", nouvel.id, nouvel.nom, commit=False)
                    eid = nouvel.id
                u.etablissement_id = eid
            else:
                u.etablissement_id = etablissement.id
            u.etablissement_libre = None
        if u.role == "acteur":
            structure = db.session.get(Structure, f.get("structure_id", type=int) or 0)
            u.structure_id = structure.id if structure else None
        if nouveau_mdp:
            u.set_password(nouveau_mdp)
        db.session.commit()
        if nouveau_mdp and u.id == current_user.id:
            login_user(u)  # l'admin change son propre mot de passe : garde cette session
        log_action("compte_modifie_admin", "utilisateur", u.id, u.role)
        flash(f"Compte {u.pseudonyme} mis à jour.", "success")
        return redirect(url_for("admin.utilisateurs"))
    return render_template("admin/utilisateur_form.html", u=u, saisie={}, **_liste_choix())


@bp.route("/utilisateurs/<int:uid>/basculer", methods=["POST"])
@role_required("admin")
def basculer_utilisateur(uid):
    u = db.session.get(User, uid) or abort(404)
    if u.id == current_user.id:
        flash("Tu ne peux pas désactiver ton propre compte.", "warning")
    elif not u.actif and u.role == "ecole" and not u.etablissement_id:
        flash("Rattache d'abord ce référent à un établissement, puis active le compte.", "warning")
        return redirect(url_for("admin.utilisateur_modifier", uid=u.id))
    else:
        u.actif = not u.actif
        u.verrouille_jusqua = None
        db.session.commit()
        log_action("compte_active" if u.actif else "compte_desactive", "utilisateur", u.id)
        flash(f"Compte {u.pseudonyme} {'activé' if u.actif else 'désactivé'}.", "success")
    return redirect(retour_sur(url_for("admin.utilisateurs")))


# --------------------------------------------------------------------------
# Établissements : CRUD
# --------------------------------------------------------------------------
@bp.route("/etablissements")
@role_required("admin")
def etablissements():
    recherche = (request.args.get("q") or "").strip()
    q = Etablissement.query
    if recherche:
        q = q.filter(Etablissement.nom.ilike(f"%{recherche}%"))
    page = q.order_by(Etablissement.region, Etablissement.nom).paginate(page=_page(), per_page=PAR_PAGE, error_out=False)
    return render_template("admin/etablissements.html", page=page, args={"q": recherche} if recherche else {}, recherche=recherche)


@bp.route("/etablissements/nouveau", methods=["GET", "POST"])
@bp.route("/etablissements/<int:eid>/modifier", methods=["GET", "POST"])
@role_required("admin")
def etablissement_form(eid=None):
    e = (db.session.get(Etablissement, eid) or abort(404)) if eid else None
    if request.method == "POST":
        nom = " ".join(safe_text(request.form.get("nom"), 150).split())
        commune = safe_text(request.form.get("commune"), 80)
        doublon = any(
            x is not e and cle_nom(x.nom) == cle_nom(nom) and cle_nom(x.commune) == cle_nom(commune)
            for x in Etablissement.query.all()
        )
        erreur = None
        if len(nom) < 2:
            erreur = "Le nom est obligatoire (2 caractères au moins)."
        elif doublon:
            erreur = "Cet établissement existe déjà dans cette commune."
        if erreur:
            refuser({"nom": erreur})
            return render_template("admin/etablissement_form.html", e=e), 400
        nouveau = e is None
        e = e or Etablissement()
        e.nom = nom
        e.type = safe_text(request.form.get("type"), 40)
        e.commune = commune
        e.region = safe_text(request.form.get("region"), 60)
        if nouveau:
            db.session.add(e)
        db.session.commit()
        log_action("etablissement_cree" if nouveau else "etablissement_modifie", "etablissement", e.id, nom)
        flash("Établissement ajouté." if nouveau else "Établissement mis à jour.", "success")
        return redirect(url_for("admin.etablissements"))
    return render_template("admin/etablissement_form.html", e=e)


@bp.route("/etablissements/<int:eid>/supprimer", methods=["POST"])
@role_required("admin")
def etablissement_supprimer(eid):
    e = db.session.get(Etablissement, eid) or abort(404)
    if User.query.filter_by(etablissement_id=e.id).first() or Signalement.query.filter_by(etablissement_id=e.id).first():
        flash("Suppression impossible : des comptes ou des signalements sont rattachés à cet établissement.", "warning")
    else:
        ActionSensibilisation.query.filter_by(etablissement_id=e.id).delete()
        db.session.delete(e)
        db.session.commit()
        log_action("etablissement_supprime", "etablissement", eid, e.nom)
        flash("Établissement supprimé.", "success")
    return redirect(url_for("admin.etablissements"))


# --------------------------------------------------------------------------
# Structures d'orientation : CRUD
# --------------------------------------------------------------------------
@bp.route("/structures")
@role_required("admin")
def structures():
    recherche = (request.args.get("q") or "").strip()
    q = Structure.query
    if recherche:
        q = q.filter(Structure.nom.ilike(f"%{recherche}%"))
    page = q.order_by(Structure.type, Structure.nom).paginate(page=_page(), per_page=PAR_PAGE, error_out=False)
    return render_template("admin/structures.html", page=page, args={"q": recherche} if recherche else {}, recherche=recherche)


@bp.route("/structures/nouveau", methods=["GET", "POST"])
@bp.route("/structures/<int:sid>/modifier", methods=["GET", "POST"])
@role_required("admin")
def structure_form(sid=None):
    st = (db.session.get(Structure, sid) or abort(404)) if sid else None
    if request.method == "POST":
        nouveau = st is None
        cible = st or Structure()
        cible.nom = safe_text(request.form.get("nom"), 150)
        cible.type = request.form.get("type") if request.form.get("type") in TYPES_STRUCTURE else "ong"
        cible.telephone = safe_text(request.form.get("telephone"), 40)
        cible.adresse = safe_text(request.form.get("adresse"), 200)
        cible.region = safe_text(request.form.get("region"), 60)
        cible.description = safe_text(request.form.get("description"), 1000)
        cible.urgence = request.form.get("urgence") == "1"
        cible.actif = request.form.get("actif") == "1"
        erreurs = {}
        if not cible.nom:
            erreurs["nom"] = "Le nom est obligatoire."
        if cible.telephone and not telephone_valide(cible.telephone):
            erreurs["telephone"] = "Numéro invalide : chiffres, espaces et + uniquement."
        if erreurs:
            db.session.rollback()
            refuser(erreurs)
            return render_template("admin/structure_form.html", e=st, saisie=st), 400
        if nouveau:
            db.session.add(cible)
        db.session.commit()
        log_action("structure_enregistree", "structure", cible.id, cible.nom)
        flash("Structure enregistrée.", "success")
        return redirect(url_for("admin.structures"))
    return render_template("admin/structure_form.html", e=st, saisie=st)


@bp.route("/structures/<int:sid>/supprimer", methods=["POST"])
@role_required("admin")
def structure_supprimer(sid):
    st = db.session.get(Structure, sid) or abort(404)
    if User.query.filter_by(structure_id=st.id).first() or Signalement.query.filter_by(structure_id=st.id).first():
        flash("Suppression impossible : des comptes ou des dossiers sont liés à cette structure. Désactive-la plutôt.", "warning")
    else:
        db.session.delete(st)
        db.session.commit()
        log_action("structure_supprimee", "structure", sid, st.nom)
        flash("Structure supprimée.", "success")
    return redirect(url_for("admin.structures"))


# --------------------------------------------------------------------------
# Ressources de prévention : CRUD
# --------------------------------------------------------------------------
def _slugify(texte):
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:150] or "ressource"


@bp.route("/ressources")
@role_required("admin")
def ressources():
    recherche = (request.args.get("q") or "").strip()
    q = Ressource.query
    if recherche:
        q = q.filter(Ressource.titre.ilike(f"%{recherche}%"))
    page = q.order_by(Ressource.ordre).paginate(page=_page(), per_page=PAR_PAGE, error_out=False)
    return render_template("admin/ressources.html", page=page, args={"q": recherche} if recherche else {}, recherche=recherche)


@bp.route("/ressources/nouveau", methods=["GET", "POST"])
@bp.route("/ressources/<int:rid>/modifier", methods=["GET", "POST"])
@role_required("admin")
def ressource_form(rid=None):
    r = (db.session.get(Ressource, rid) or abort(404)) if rid else None
    if request.method == "POST":
        nouveau = r is None
        cible = r or Ressource()
        cible.titre = safe_text(request.form.get("titre"), 160)
        cible.resume = safe_text(request.form.get("resume"), 300)
        cible.contenu = safe_text(request.form.get("contenu"), 20000)
        cible.public = request.form.get("public") if request.form.get("public") in ("mineur", "parent", "ecole", "tous") else "tous"
        cible.langue = request.form.get("langue") if request.form.get("langue") in ("fr", "wo") else "fr"
        saisi = (request.form.get("ordre") or "").strip()
        erreurs = {}
        if not cible.titre:
            erreurs["titre"] = "Le titre est obligatoire."
        if not cible.contenu:
            erreurs["contenu"] = "Le contenu est obligatoire."
        if saisi and not (saisi.isdecimal() and int(saisi) <= 9999):
            erreurs["ordre"] = "Entre un nombre entier entre 0 et 9999."
        cible.publie = request.form.get("publie") == "1"
        if erreurs:
            db.session.rollback()
            refuser(erreurs)
            return render_template("admin/ressource_form.html", e=r, saisie=r), 400
        cible.ordre = int(saisi or 0)
        if nouveau:
            base = _slugify(cible.titre)
            slug, i = base, 2
            while Ressource.query.filter_by(slug=slug).first():
                slug, i = f"{base}-{i}", i + 1
            cible.slug = slug
            db.session.add(cible)
        db.session.commit()
        log_action("ressource_enregistree", "ressource", cible.id, cible.titre)
        flash("Ressource enregistrée.", "success")
        return redirect(url_for("admin.ressources"))
    return render_template("admin/ressource_form.html", e=r, saisie=r)


@bp.route("/ressources/<int:rid>/supprimer", methods=["POST"])
@role_required("admin")
def ressource_supprimer(rid):
    r = db.session.get(Ressource, rid) or abort(404)
    db.session.delete(r)
    db.session.commit()
    log_action("ressource_supprimee", "ressource", rid, r.titre)
    flash("Ressource supprimée.", "success")
    return redirect(url_for("admin.ressources"))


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
    pagination = q.order_by(JournalAudit.id.desc()).paginate(page=page, per_page=PAR_PAGE, error_out=False)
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
