"""Briques de sécurité : chiffrement, contrôle d'accès par rôle, journal d'audit.

- Chiffrement symétrique Fernet (AES-128-CBC + HMAC-SHA256) pour les textes
  sensibles en base et pour les fichiers de preuve sur disque.
- Décorateur ``role_required`` pour le contrôle d'accès (RBAC).
- Journal d'audit chaîné : chaque entrée contient le hash de la précédente,
  toute modification a posteriori casse la chaîne (traçabilité, chap. 5.6).
"""
import hashlib
import ipaddress
import os
import re
import secrets
import string
import threading
import time
import unicodedata
from datetime import datetime, timezone
from functools import wraps
from urllib.parse import urlsplit

from cryptography.fernet import Fernet, InvalidToken
from flask import abort, current_app, flash, redirect, request, session, url_for
from flask_login import current_user, logout_user
from sqlalchemy.types import Text, TypeDecorator

_fernet = None


def init_crypto(app):
    """Charge la clé Fernet depuis la config ou instance/fernet.key (créée si absente)."""
    global _fernet
    key = app.config.get("FERNET_KEY")
    if not key:
        os.makedirs(app.instance_path, exist_ok=True)
        key_path = os.path.join(app.instance_path, "fernet.key")
        if os.path.exists(key_path):
            with open(key_path, "rb") as f:
                key = f.read().strip()
        else:
            key = Fernet.generate_key()
            with open(key_path, "wb") as f:
                f.write(key)
            os.chmod(key_path, 0o600)
    if isinstance(key, str):
        key = key.encode()
    _fernet = Fernet(key)


def get_fernet():
    if _fernet is None:
        raise RuntimeError("Chiffrement non initialisé")
    return _fernet


def encrypt_bytes(data: bytes) -> bytes:
    return get_fernet().encrypt(data)


def decrypt_bytes(token: bytes) -> bytes:
    return get_fernet().decrypt(token)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class EncryptedText(TypeDecorator):
    """Colonne texte chiffrée de façon transparente (au repos en base)."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return get_fernet().encrypt(value.encode("utf-8")).decode("ascii")

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        try:
            return get_fernet().decrypt(value.encode("ascii")).decode("utf-8")
        except InvalidToken:
            return "[contenu illisible : clé de chiffrement différente]"


# --------------------------------------------------------------------------
# Contrôle d'accès
# --------------------------------------------------------------------------
def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return current_app.login_manager.unauthorized()
            if current_user.role not in roles:
                log_action("acces_refuse", details=request.path)
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def fermer_session_apres_mot_de_passe():
    """Après un changement de son mot de passe : déconnexion, puis retour à la connexion.

    Les autres sessions tombent aussi, car l'empreinte du mot de passe fait partie
    de l'identifiant de session (voir User.get_id).
    """
    langue = session.get("langue")
    logout_user()
    session.clear()
    if langue:
        session["langue"] = langue
    flash("Mot de passe modifié. Reconnecte-toi avec le nouveau mot de passe.", "success")
    return redirect(url_for("auth.login"))


# --------------------------------------------------------------------------
# Redirections et limitation de débit
# --------------------------------------------------------------------------
def retour_sur(defaut):
    """Page précédente si elle appartient au site, sinon « defaut » (pas de redirection ouverte)."""
    ref = request.referrer
    if ref:
        cible = urlsplit(ref)
        if cible.scheme in ("http", "https") and cible.netloc == request.host:
            return ref
    return defaut


_verrou_debit = threading.Lock()


def trop_de_demandes(cle, maximum, secondes, identite=None):
    """Compte les envois par origine sur une fenêtre glissante, en mémoire seulement.

    L'adresse n'est jamais enregistrée : seule son empreinte salée reste en mémoire,
    le temps de la fenêtre. Le compteur est propre à chaque processus serveur.
    """
    origine = identite or request.remote_addr or "?"
    jeton = hashlib.sha256(f"{current_app.config['SECRET_KEY']}|{cle}|{origine}".encode()).hexdigest()
    maintenant = time.monotonic()
    with _verrou_debit:
        compteurs = current_app.extensions.setdefault("debit", {})
        if len(compteurs) > 5000:  # borne la mémoire
            compteurs.clear()
        essais = [t for t in compteurs.get(jeton, []) if maintenant - t < secondes]
        if len(essais) >= maximum:
            compteurs[jeton] = essais
            return True
        essais.append(maintenant)
        compteurs[jeton] = essais
    return False


# --------------------------------------------------------------------------
# Saisies refusées
# --------------------------------------------------------------------------
_JAMAIS_RENVOYES = {"csrf_token", "mot_de_passe", "confirmation", "actuel", "nouveau", "code"}


def refuser(erreurs):
    """Signale des erreurs {champ: message} sur la page qui va être affichée.

    Elles apparaissent en haut de page et sous chaque champ, et la saisie est conservée
    (sauf mots de passe et codes secrets). Rien n'est stocké dans le cookie de session.
    """
    request.erreurs_saisie = erreurs
    request.valeurs_saisie = {k: v for k, v in request.form.items() if k not in _JAMAIS_RENVOYES}
    for message in erreurs.values():
        flash(message, "danger")


def telephone_valide(numero):
    return bool(re.fullmatch(r"\+?[0-9 ().\-]+", numero)) and 2 <= sum(c.isdigit() for c in numero) <= 15


# --------------------------------------------------------------------------
# Codes et références
# --------------------------------------------------------------------------
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O, 1/I pour éviter les confusions


def random_code(length=8):
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def new_reference():
    return f"AX-{datetime.now(timezone.utc):%Y}-{random_code(6)}"


def strong_enough(password: str) -> bool:
    return (
        len(password) >= 8
        and any(c.isdigit() for c in password)
        and any(c.isalpha() for c in password)
    )


# --------------------------------------------------------------------------
# Journal d'audit chaîné
# --------------------------------------------------------------------------
def _entry_hash(prev_hash, horodatage, user_id, action, objet_type, objet_id, details):
    payload = "|".join(
        str(x) for x in (prev_hash, horodatage.isoformat(), user_id, action, objet_type, objet_id, details)
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def anonymiser_ip(adresse):
    """Masque la fin de l'adresse (IPv4 : dernier octet ; IPv6 : au-delà de 48 bits)."""
    if not adresse:
        return None
    try:
        ip = ipaddress.ip_address(adresse)
    except ValueError:
        return None
    if ip.version == 4:
        return str(ipaddress.ip_network(f"{adresse}/24", strict=False).network_address)
    return str(ipaddress.ip_network(f"{adresse}/48", strict=False).network_address)


def log_action(action, objet_type=None, objet_id=None, details=None, user=None, commit=True):
    from .extensions import db
    from .models import JournalAudit

    u = user if user is not None else (current_user if current_user and current_user.is_authenticated else None)
    last = JournalAudit.query.order_by(JournalAudit.id.desc()).first()
    prev_hash = last.hash if last else "GENESIS"
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    # Anonymat : aucune adresse pour une action sans compte ; tronquée sinon.
    ip = None
    if u is not None:
        try:
            ip = anonymiser_ip(request.remote_addr)
        except RuntimeError:
            ip = None
    entry = JournalAudit(
        horodatage=now,
        user_id=u.id if u else None,
        role=u.role if u else "anonyme",
        action=action,
        objet_type=objet_type,
        objet_id=objet_id,
        details=details,
        ip=ip,
        hash_precedent=prev_hash,
        hash=_entry_hash(prev_hash, now, u.id if u else None, action, objet_type, objet_id, details),
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry


def verify_audit_chain():
    """Retourne (ok, id_de_la_premiere_entree_alteree_ou_None)."""
    from .models import JournalAudit

    prev = "GENESIS"
    for e in JournalAudit.query.order_by(JournalAudit.id.asc()).all():
        expected = _entry_hash(prev, e.horodatage, e.user_id, e.action, e.objet_type, e.objet_id, e.details)
        if e.hash_precedent != prev or e.hash != expected:
            return False, e.id
        prev = e.hash
    return True, None


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


MIMES = {
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
    "pdf": "application/pdf", "txt": "text/plain", "mp4": "video/mp4", "mp3": "audio/mpeg",
    "m4a": "audio/mp4", "ogg": "audio/ogg",
}


def mime_de(nom):
    return MIMES.get((nom or "").rsplit(".", 1)[-1].lower(), "application/octet-stream")


def safe_text(value, maxlen=5000):
    value = "".join(ch for ch in (value or "") if ch in string.printable or ord(ch) > 127).strip()
    # Un texte fait uniquement d'espaces ou de caractères invisibles compte comme vide.
    if all(ch.isspace() or unicodedata.category(ch) == "Cf" for ch in value):
        return ""
    return value[:maxlen]


def email_valide(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email or "")) and len(email) <= 120


def pseudo_valide(pseudo):
    return 3 <= len(pseudo) <= 40 and all(c.isalnum() or c in "._-" for c in pseudo)
