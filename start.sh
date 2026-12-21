#!/bin/sh
# Commande de démarrage (Render) : modèle de détection si absent, administrateur initial, puis gunicorn.
set -e
[ -f instance/modele_detection.joblib ] || flask --app run train
flask --app run bootstrap
exec gunicorn wsgi:app --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4 --timeout 60 --access-logfile -
