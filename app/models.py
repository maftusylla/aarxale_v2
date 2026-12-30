"""Modèle de données (chap. 5.3 du mémoire).

Principes de minimisation (loi n° 2008-12) :
- le mineur s'inscrit avec un pseudonyme et une tranche d'âge, sans nom réel ;
- les descriptions, messages et preuves sont chiffrés au repos ;
- un signalement peut être déposé sans compte (code de suivi haché).
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager
from .security import EncryptedText


def utcnow():
    """Horodatage UTC « naïf » (stocké sans fuseau, compatible SQLite et PostgreSQL)."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


# --------------------------------------------------------------------------
# Référentiels
# --------------------------------------------------------------------------
ROLES = {
    "mineur": "Mineur",
    "parent": "Parent / représentant légal",
    "ecole": "Référent d'établissement scolaire",
    "acteur": "Acteur habilité",
    "admin": "Administrateur",
}

TRANCHES_AGE = ["moins de 10 ans", "10-12 ans", "13-15 ans", "16-17 ans"]

CATEGORIES = {
    "insultes": "Insultes ou moqueries",
    "menaces": "Menaces",
    "humiliation": "Humiliations répétées",
    "rumeurs": "Rumeurs ou fausses informations",
    "usurpation": "Faux compte / usurpation d'identité",
    "contenu_intime": "Photos ou vidéos partagées sans accord",
    "chantage": "Chantage (« sextorsion », argent, menaces de publier)",
    "collectif": "Harcèlement en groupe",
    "exclusion": "Exclusion d'un groupe, isolement",
    "autre": "Autre",
}

PLATEFORMES = ["WhatsApp", "TikTok", "Facebook", "Instagram", "Snapchat", "Telegram", "SMS / appels", "Jeu en ligne", "Autre"]

FREQUENCES = {"une_fois": "Une seule fois", "plusieurs": "Plusieurs fois", "continu": "Presque tous les jours"}

AUTEUR_TYPES = {
    "eleve": "Un(e) élève / un(e) jeune",
    "adulte_connu": "Un adulte que je connais",
    "adulte_inconnu": "Un adulte inconnu",
    "groupe": "Un groupe de personnes",
    "inconnu": "Je ne sais pas",
}

DECLARANTS = {"victime": "La victime elle-même", "parent": "Un parent", "ecole": "L'établissement scolaire", "temoin": "Un témoin"}

STATUTS = {
    "nouveau": "Reçu",
    "en_analyse": "En cours d'analyse",
    "en_cours": "Prise en charge en cours",
    "oriente": "Orienté vers une structure",
    "clos": "Clôturé",
}

URGENCES = {"faible": "Faible", "moyenne": "Moyenne", "elevee": "Élevée", "critique": "Critique"}
URGENCE_ORDRE = {"critique": 0, "elevee": 1, "moyenne": 2, "faible": 3}

TYPES_STRUCTURE = {
    "ecoute": "Ligne d'écoute",
    "police": "Police / gendarmerie",
    "justice": "Justice",
    "social": "Protection sociale de l'enfance",
    "sante": "Santé / soutien psychologique",
    "ong": "ONG / association",
    "numerique": "Régulation / données personnelles",
}


# --------------------------------------------------------------------------
# Utilisateurs
# --------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "utilisateurs"

    id = db.Column(db.Integer, primary_key=True)
    pseudonyme = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    nom_affiche = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="mineur")
    tranche_age = db.Column(db.String(20))
    langue = db.Column(db.String(2), default="fr")
    actif = db.Column(db.Boolean, default=True)
    code_liaison = db.Column(db.String(12), unique=True)

    etablissement_id = db.Column(db.Integer, db.ForeignKey("etablissements.id"))
    structure_id = db.Column(db.Integer, db.ForeignKey("structures.id"))
    etablissement_libre = db.Column(EncryptedText)  # nom saisi quand il n'est pas dans la liste

    tentatives_echouees = db.Column(db.Integer, default=0)
    verrouille_jusqua = db.Column(db.DateTime)
    cree_le = db.Column(db.DateTime, default=utcnow)
    derniere_connexion = db.Column(db.DateTime)

    etablissement = db.relationship("Etablissement")
    structure = db.relationship("Structure")

    def set_password(self, pwd):
        self.password_hash = generate_password_hash(pwd)

    def check_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)

    def get_id(self):
        # L'empreinte du mot de passe fait partie de l'identifiant de session :
        # changer le mot de passe déconnecte les autres appareils.
        return f"{self.id}:{self._empreinte_session()}"

    def _empreinte_session(self):
        return hashlib.sha256(self.password_hash.encode()).hexdigest()[:16]

    @property
    def is_active(self):
        return bool(self.actif)

    @property
    def est_verrouille(self):
        return self.verrouille_jusqua is not None and self.verrouille_jusqua > utcnow()

    def enregistrer_echec(self, max_tentatives, minutes):
        self.tentatives_echouees = (self.tentatives_echouees or 0) + 1
        if self.tentatives_echouees >= max_tentatives:
            self.verrouille_jusqua = utcnow() + timedelta(minutes=minutes)
            self.tentatives_echouees = 0

    @property
    def libelle(self):
        return self.nom_affiche or self.pseudonyme

    @property
    def role_libelle(self):
        return ROLES.get(self.role, self.role)

    def enfants(self):
        return [l.mineur for l in LienParental.query.filter_by(parent_id=self.id, actif=True).all()]


@login_manager.user_loader
def load_user(identifiant):
    uid, _, empreinte = str(identifiant).partition(":")
    u = db.session.get(User, int(uid)) if uid.isdigit() else None
    if u is None or not u.actif or empreinte != u._empreinte_session():
        return None
    return u


class LienParental(db.Model):
    __tablename__ = "liens_parentaux"
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"), nullable=False)
    mineur_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"), nullable=False)
    actif = db.Column(db.Boolean, default=True)
    cree_le = db.Column(db.DateTime, default=utcnow)

    parent = db.relationship("User", foreign_keys=[parent_id])
    mineur = db.relationship("User", foreign_keys=[mineur_id])
    __table_args__ = (db.UniqueConstraint("parent_id", "mineur_id"),)


class Etablissement(db.Model):
    __tablename__ = "etablissements"
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(40), default="Collège / Lycée")
    commune = db.Column(db.String(80))
    region = db.Column(db.String(60))


class Structure(db.Model):
    """Structure vers laquelle une victime peut être orientée."""

    __tablename__ = "structures"
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    telephone = db.Column(db.String(40))
    adresse = db.Column(db.String(200))
    region = db.Column(db.String(60))
    description = db.Column(db.Text)
    urgence = db.Column(db.Boolean, default=False)  # affichée sur la page « Danger immédiat »
    actif = db.Column(db.Boolean, default=True)

    @property
    def type_libelle(self):
        return TYPES_STRUCTURE.get(self.type, self.type)


# --------------------------------------------------------------------------
# Signalements
# --------------------------------------------------------------------------
class Signalement(db.Model):
    __tablename__ = "signalements"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(20), unique=True, nullable=False, index=True)
    code_suivi_hash = db.Column(db.String(255))  # signalement anonyme
    essais_suivi = db.Column(db.Integer, default=0)  # échecs consécutifs du code de suivi
    suivi_bloque_jusqua = db.Column(db.DateTime)

    declarant_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    victime_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    declarant_type = db.Column(db.String(20), default="victime")

    categorie = db.Column(db.String(30), nullable=False)
    plateforme = db.Column(db.String(40))
    description = db.Column(EncryptedText, nullable=False)
    date_faits = db.Column(db.Date)
    frequence = db.Column(db.String(20))
    auteur_type = db.Column(db.String(20))
    danger_immediat = db.Column(db.Boolean, default=False)
    contenu_intime = db.Column(db.Boolean, default=False)
    victime_tranche_age = db.Column(db.String(20))

    etablissement_id = db.Column(db.Integer, db.ForeignKey("etablissements.id"))
    etablissement_libre = db.Column(EncryptedText)  # nom saisi quand il n'est pas dans la liste
    partage_parents = db.Column(db.Boolean, default=False)
    partage_ecole = db.Column(db.Boolean, default=False)

    statut = db.Column(db.String(20), default="nouveau", index=True)
    urgence = db.Column(db.String(20), default="faible", index=True)
    score_urgence = db.Column(db.Integer, default=0)
    urgence_manuelle = db.Column(db.Boolean, default=False)  # niveau fixé par un acteur : une nouvelle analyse ne le change plus
    score_detection = db.Column(db.Float, default=0.0)
    detection_json = db.Column(db.Text)  # pas de contenu brut, seulement les catégories/score

    acteur_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    structure_id = db.Column(db.Integer, db.ForeignKey("structures.id"))

    cree_le = db.Column(db.DateTime, default=utcnow, index=True)
    maj_le = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    clos_le = db.Column(db.DateTime)

    declarant = db.relationship("User", foreign_keys=[declarant_id])
    victime = db.relationship("User", foreign_keys=[victime_id])
    acteur = db.relationship("User", foreign_keys=[acteur_id])
    structure = db.relationship("Structure")
    etablissement = db.relationship("Etablissement")
    preuves = db.relationship("Preuve", backref="signalement", cascade="all, delete-orphan", order_by="Preuve.cree_le")
    suivis = db.relationship("Suivi", backref="signalement", cascade="all, delete-orphan", order_by="Suivi.cree_le")

    @property
    def detection(self):
        return json.loads(self.detection_json) if self.detection_json else {}

    @property
    def categorie_libelle(self):
        return CATEGORIES.get(self.categorie, self.categorie)

    @property
    def statut_libelle(self):
        return STATUTS.get(self.statut, self.statut)

    @property
    def urgence_libelle(self):
        return URGENCES.get(self.urgence, self.urgence)

    def suivis_visibles(self):
        return [s for s in self.suivis if s.visible_declarant]

    # ---- Règles d'accès (chap. 4.6, règles de gestion) ----
    def peut_voir(self, user):
        if user is None or not user.is_authenticated:
            return False
        if user.role in ("acteur", "admin"):
            return True
        if user.id in (self.declarant_id, self.victime_id):
            return True
        if user.role == "parent" and self.partage_parents and self.victime_id:
            return LienParental.query.filter_by(parent_id=user.id, mineur_id=self.victime_id, actif=True).first() is not None
        if user.role == "ecole" and self.partage_ecole and user.etablissement_id:
            return user.etablissement_id == self.etablissement_id
        return False


class Preuve(db.Model):
    """Élément de preuve : fichier chiffré sur disque ou texte collé chiffré en base."""

    __tablename__ = "preuves"
    id = db.Column(db.Integer, primary_key=True)
    signalement_id = db.Column(db.Integer, db.ForeignKey("signalements.id"), nullable=False)
    type = db.Column(db.String(10), default="fichier")  # fichier | texte
    nom_original = db.Column(EncryptedText)
    fichier_stocke = db.Column(db.String(80))  # nom aléatoire sur disque (EVIDENCE_STORAGE=disk)
    contenu_chiffre = db.Column(db.LargeBinary)  # contenu chiffré en base (EVIDENCE_STORAGE=db)
    mime = db.Column(db.String(80))
    taille = db.Column(db.Integer)
    sha256 = db.Column(db.String(64), nullable=False)  # empreinte du contenu ORIGINAL (intégrité)
    texte = db.Column(EncryptedText)
    commentaire = db.Column(EncryptedText)
    score_detection = db.Column(db.Float)
    deposee_par_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    cree_le = db.Column(db.DateTime, default=utcnow)

    deposee_par = db.relationship("User")


class Suivi(db.Model):
    """Historique du dossier : changements de statut, notes internes, messages."""

    __tablename__ = "suivis"
    id = db.Column(db.Integer, primary_key=True)
    signalement_id = db.Column(db.Integer, db.ForeignKey("signalements.id"), nullable=False)
    auteur_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    type = db.Column(db.String(20), default="message")  # statut | note | message | orientation | systeme
    contenu = db.Column(EncryptedText)
    visible_declarant = db.Column(db.Boolean, default=True)
    cree_le = db.Column(db.DateTime, default=utcnow)

    auteur = db.relationship("User")


# --------------------------------------------------------------------------
# Prévention / sensibilisation
# --------------------------------------------------------------------------
class Ressource(db.Model):
    __tablename__ = "ressources"
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(160), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False)
    public = db.Column(db.String(20), default="tous")  # mineur | parent | ecole | tous
    langue = db.Column(db.String(2), default="fr")
    resume = db.Column(db.String(300))
    contenu = db.Column(db.Text, nullable=False)
    ordre = db.Column(db.Integer, default=0)
    publie = db.Column(db.Boolean, default=True)


class ActionSensibilisation(db.Model):
    __tablename__ = "actions_sensibilisation"
    id = db.Column(db.Integer, primary_key=True)
    etablissement_id = db.Column(db.Integer, db.ForeignKey("etablissements.id"), nullable=False)
    titre = db.Column(db.String(160), nullable=False)
    date = db.Column(db.Date)
    participants = db.Column(db.Integer)
    description = db.Column(db.Text)
    cree_par_id = db.Column(db.Integer, db.ForeignKey("utilisateurs.id"))
    cree_le = db.Column(db.DateTime, default=utcnow)


# --------------------------------------------------------------------------
# Traçabilité
# --------------------------------------------------------------------------
class JournalAudit(db.Model):
    __tablename__ = "journal_audit"
    id = db.Column(db.Integer, primary_key=True)
    horodatage = db.Column(db.DateTime, nullable=False, index=True)
    user_id = db.Column(db.Integer)
    role = db.Column(db.String(20))
    action = db.Column(db.String(60), nullable=False, index=True)
    objet_type = db.Column(db.String(30))
    objet_id = db.Column(db.Integer)
    details = db.Column(db.String(300))
    ip = db.Column(db.String(45))
    hash_precedent = db.Column(db.String(64), nullable=False)
    hash = db.Column(db.String(64), nullable=False)
