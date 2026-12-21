FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/aarxale

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home appuser && mkdir -p instance && chown -R appuser /srv/aarxale
USER appuser

EXPOSE 8000
# Au démarrage : modèle de détection entraîné s'il est absent, administrateur créé via ADMIN_PSEUDO/ADMIN_PASSWORD,
# puis gunicorn sur le port fourni par l'hébergeur (PORT, 8000 par défaut).
CMD ["sh", "-c", "[ -f instance/modele_detection.joblib ] || flask --app run train; flask --app run bootstrap; exec gunicorn wsgi:app --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 60 --access-logfile -"]
