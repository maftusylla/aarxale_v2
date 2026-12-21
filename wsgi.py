"""Point d'entrée WSGI pour la production : gunicorn wsgi:app"""
from run import app  # noqa: F401
