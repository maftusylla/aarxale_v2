# Déployer AarXale

## A. Sur un serveur (VPS Ubuntu + domaine) — recommandé

1. Pointer le DNS du domaine (enregistrement A) vers l'IP du serveur ; ouvrir les ports 80 et 443.
2. Installer Docker : `curl -fsSL https://get.docker.com | sh`
3. Copier le projet sur le serveur (`git clone` ou `scp`), puis :
   ```bash
   cp .env.prod.example .env.prod      # remplir SECRET_KEY, FERNET_KEY, POSTGRES_PASSWORD, DOMAINE
   export $(grep -E '^(POSTGRES_PASSWORD|DOMAINE)=' .env.prod | xargs)
   docker compose -f docker-compose.prod.yml up -d --build
   ```
4. Créer l'administrateur (aucune donnée de démonstration en production) :
   ```bash
   docker compose -f docker-compose.prod.yml exec app flask --app run create-admin <pseudonyme>
   ```
5. Vérifier : `https://<domaine>` répond, puis `docker compose -f docker-compose.prod.yml exec app flask --app run verify-audit`.

HTTPS est obtenu automatiquement par Caddy (Let's Encrypt).

## B. Render (gratuit) + sonde de réveil

Voir le guide pas à pas fourni avec le projet : `render.yaml` décrit le service web et la base PostgreSQL.
Limites du plan gratuit : service endormi après 15 min sans visite (réveil ~1 min), **aucun disque persistant**
(les preuves jointes sont perdues au redémarrage), base gratuite supprimée après 30 jours + 14 jours de grâce.
Un cron externe (cron-job.org) appelle `/sante` toutes les 10 minutes pour garder le service éveillé.

## À ne pas oublier

- **Sauvegarder `FERNET_KEY`** (gestionnaire de mots de passe) : sans elle, descriptions et preuves chiffrées sont illisibles.
- Ne jamais lancer `seed` ni utiliser les comptes `Demo2026!` en ligne.
- Sauvegardes : `docker compose exec db pg_dump -U aarxale aarxale > sauvegarde.sql` et le volume `instance`.
- Mise à jour : `git pull && docker compose -f docker-compose.prod.yml up -d --build`.
- Purge périodique : `flask --app run purge` (cron).
- Schéma : pas de migrations ; en cas de nouvelles colonnes sur une base existante, il faut les ajouter ou recréer la base.
