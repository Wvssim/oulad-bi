# Déploiement de l'application de gestion OULAD

Ce guide couvre le déploiement de `backend/` (FastAPI) et `frontend/` (React/Vite),
indépendamment du DWH PostgreSQL (le backend lit des instantanés CSV déjà exportés
dans `backend/data/`, voir `scripts/export_dwh_snapshot.py`). Le DWH, l'ETL et
Power BI restent locaux, conformément à la contrainte du projet.

## Offres retenues (vérifiées le 10 décembre 2026)

Les offres gratuites changent souvent ; voici ce qui a été vérifié à cette date,
sources à l'appui :

- **API → [Render](https://render.com/pricing)**, plan Free (Web Service) :
  750 h/mois, 512 Mo de RAM, **aucune carte bancaire requise pour un service
  gratuit**. Limite réelle : le service **se met en veille après 15 min
  d'inactivité** et met jusqu'à ~1 min à se réveiller à la requête suivante.
- **Frontend → [Vercel](https://vercel.com/docs/plans/hobby)**, plan Hobby :
  gratuit, réservé à un usage personnel/non commercial (convient à un PFA
  académique). Pas de mise en veille (hébergement statique).
- **Alternative API envisagée (Fly.io)** : écartée comme choix par défaut.
  Les sources consultées sont contradictoires sur l'existence actuelle d'un
  palier gratuit pour un nouveau compte (la plupart indiquent que Fly.io a mis
  fin à ses allocations gratuites pour les nouveaux comptes depuis 2024, avec
  une annonce plus récente ambiguë). `flyctl` reste installé sur la machine de
  développement si Render ne convenait pas : voir le plan B plus bas.

## 1. Préparer le dépôt

Le dépôt GitHub existant (`Wvssim/oulad-bi`) est réutilisé tel quel : Render et
Vercel se connectent directement dessus (pas besoin de dépôt séparé).

```powershell
git add backend frontend docker-compose.yml README_DEPLOIEMENT.md scripts/export_dwh_snapshot.py
git commit -m "Ajoute l'application de gestion (backend FastAPI + frontend React) et son deploiement"
git push
```

## 2. Déployer l'API sur Render

1. Sur [render.com](https://render.com), **New + → Web Service**, connecter le
   dépôt GitHub `Wvssim/oulad-bi`.
2. **Root Directory** : `backend`
3. **Runtime** : Docker (Render détecte `backend/Dockerfile` automatiquement).
4. **Plan** : Free.
5. **Variables d'environnement** (onglet Environment) :
   - `ALLOWED_ORIGINS` = `https://<ton-projet>.vercel.app` (à renseigner après
     l'étape 3, une fois l'URL Vercel connue — mettre à jour et redéployer).
6. Déployer. Render fournit une URL du type `https://oulad-bi-api.onrender.com`.
7. Vérifier : `curl https://oulad-bi-api.onrender.com/health` → `{"status":"ok"}`.

Le modèle entraîné (`backend/ml/model.joblib`) et les instantanés CSV
(`backend/data/*.csv`) sont versionnés dans le dépôt : aucune étape d'entraînement
ni d'export n'est nécessaire au déploiement.

## 3. Déployer le frontend sur Vercel

1. Sur [vercel.com](https://vercel.com), **Add New → Project**, importer le
   même dépôt GitHub.
2. **Root Directory** : `frontend`
3. **Framework Preset** : Vite (détecté automatiquement).
4. **Variables d'environnement** :
   - `VITE_API_URL` = l'URL Render de l'étape 2 (ex. `https://oulad-bi-api.onrender.com`)
   - `VITE_POWERBI_EMBED_URL` = laisser vide sauf si le rapport Power BI a été
     publié sur le web (voir `powerbi/01_connexion_et_modele.md`) ; sinon la
     page Analytique affiche automatiquement les captures statiques.
5. Déployer. Vercel fournit une URL du type `https://oulad-bi.vercel.app`.
6. Revenir sur Render (étape 2.5) et mettre à jour `ALLOWED_ORIGINS` avec cette
   URL exacte, puis redéployer le service Render pour que CORS fonctionne.

## 4. Configuration CORS

Le backend lit `ALLOWED_ORIGINS` (liste d'origines séparées par des virgules,
voir `backend/app/config.py`) et les passe telles quelles à `CORSMiddleware`.
En local : `http://localhost:5173`. En production : l'URL Vercel exacte
(schéma + domaine, sans slash final). Mettre plusieurs origines si besoin :
`ALLOWED_ORIGINS=http://localhost:5173,https://oulad-bi.vercel.app`.

## 5. Risque de mise en veille (Render Free) et plan B

Le plan Free de Render met le service en veille après 15 minutes sans requête ;
la requête suivante attend son réveil (jusqu'à ~1 minute). Impact concret :
la première ouverture du tableau de bord après une pause peut sembler bloquée.

**Mitigations, par ordre de préférence :**

1. **Dans l'UI** (déjà en place) : les états de chargement explicites
   (`Chargement en cours…`) évitent une impression de page cassée pendant
   l'attente — c'est suffisant pour une démonstration ou une soutenance.
2. **Ping périodique** : un service externe gratuit (ex. cron-job.org,
   UptimeRobot) qui appelle `GET /health` toutes les 10 minutes maintient
   l'API éveillée pendant les heures d'usage prévisibles (ex. jour de la
   soutenance). À activer manuellement avant la démonstration, pas en
   permanence (ça consomme le quota de 750 h/mois, largement suffisant pour
   un usage ponctuel).
3. **Plan B complet si Render devient inutilisable** : redéployer `backend/`
   sur Fly.io (`flyctl launch` depuis `backend/`, `flyctl deploy`) en
   vérifiant au préalable l'offre réellement active sur
   [fly.io/docs/about/pricing](https://fly.io/docs/about/pricing) ; sinon,
   exécuter l'API et le frontend en local via `docker compose up` et présenter
   la démonstration en local (toujours gratuit, zéro dépendance réseau).

## 6. Service unique (v9) — un Dockerfile pour tout

À partir de la v9, un seul `Dockerfile` à la racine construit le frontend Vite **et** lance le backend FastAPI qui sert les fichiers statiques (`frontend/dist/`) en plus de l'API. Plus besoin d'héberger le frontend séparément.

```powershell
# Build et démarrage local
docker build -t oulad-bi .
docker run -p 8000:8000 oulad-bi
# App disponible sur http://localhost:8000
# API doc : http://localhost:8000/docs
```

Variables d'environnement disponibles au moment du `docker build` (passer avec `--build-arg`) :

| Variable | Défaut | Description |
|---|---|---|
| `VITE_API_URL` | `""` (même domaine) | URL absolue de l'API si différent de l'origin |
| `VITE_MODE_DEMO` | `""` | Mettre `lecture` pour masquer les pages complètes |
| `VITE_POWERBI_EMBED_URL` | `""` | URL embed Power BI (optionnelle) |

### Déploiement Railway / Render (single service)

Render et Railway peuvent utiliser le Dockerfile racine directement :

- **Railway** : connecter le dépôt, Railway détecte `Dockerfile` automatiquement, déploie sur le port 8000.
- **Render** : _New → Web Service_, Root Directory = `.` (racine), Runtime = Docker.

L'URL produite est unique et sert à la fois l'API et le frontend.

### Vérification du déploiement

```powershell
python scripts/verifier_deploiement.py --url http://localhost:8000
# ou
python scripts/verifier_deploiement.py --url https://<ton-service>.onrender.com
```

## 6b. Lancement local complet (sans Docker)

```powershell
# Terminal 1 — backend
cd backend
..\.venv\Scripts\uvicorn app.main:app --reload

# Terminal 2 — frontend (dev)
cd frontend
npm run dev
```

Aucune dépendance au DWH PostgreSQL : le backend lit `backend/data/*.csv`
(regénérables avec `python scripts/export_dwh_snapshot.py` si le DWH change).

## 7. Nouvelles routes v2 et migration SQLite

### Nouvelle route `/modele/metriques`

La v2 expose une route supplémentaire :

- `GET /modele/metriques` → retourne les métriques complètes du modèle ML (AUC, F1, fenêtres d'alerte, équité, raisons SHAP). Alimentée par `backend/ml/metrics.json`, déjà présent dans le dépôt — aucune étape supplémentaire.

Le frontend affiche cette route sur la page `/modele` (accessible via la navigation principale). Aucune variable d'environnement supplémentaire n'est nécessaire.

### Migration SQLite automatique

La base SQLite des interventions (`backend/data/interventions.db`) est créée et migrée **automatiquement au démarrage** du backend (`backend/app/database.py` appelle `Base.metadata.create_all`). En v2, la colonne `resultat_suivi` a été ajoutée à la table `interventions` : si la base existe déjà sans cette colonne (Render ou déploiement existant), il suffit de **supprimer le fichier `.db` sur le serveur** et de redéployer — la migration recrée la table proprement. Sur un déploiement Render, le plan Free utilise un système de fichiers éphémère : la base est recréée à chaque démarrage de toute façon.

## Sources consultées

- [Render — Pricing](https://render.com/pricing)
- [Render — Platforms with a real free tier for developers in 2026](https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026)
- [Vercel — Hobby plan](https://vercel.com/docs/plans/hobby)
- [Fly.io — Pricing](https://fly.io/docs/about/pricing)
- [Fly.io — community thread, "Free tier is dead?"](https://community.fly.io/t/free-tier-is-dead/20651)
