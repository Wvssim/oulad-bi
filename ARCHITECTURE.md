# Architecture du système décisionnel OULAD

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                        OULAD Raw Data                           │
│  (CSV Open University : studentInfo, studentVle, assessments…)  │
└─────────────────────────┬───────────────────────────────────────┘
                          │ ETL (Airflow + dbt)
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Data Warehouse (PostgreSQL)                    │
│   dim_etudiant · dim_module · fact_resultat                     │
│   fact_evaluation · agg_engagement_semaine                      │
└──────────────┬──────────────────────────────────────────────────┘
               │ export_dwh_snapshot.py → CSV                     │ ML training
               ▼                                                  ▼
┌──────────────────────────┐              ┌───────────────────────────────┐
│   backend/data/*.csv     │              │  train_dropout_model_v2.py    │
│   (snapshots read-only)  │              │  Gradient Boosting (sklearn)  │
└──────────┬───────────────┘              │  → model.joblib + metrics.json│
           │                             └───────────────────────────────┘
           ▼
┌──────────────────────────────────────────────────────────────────┐
│                  FastAPI Backend (Python 3.12)                   │
│                                                                  │
│  GET  /etudiants             → liste paginée + filtres           │
│  GET  /etudiants/{id}        → fiche étudiant + engagement       │
│  POST /predict               → score risque + raisons (SHAP)    │
│  GET  /interventions         → liste interventions (SQLite)      │
│  POST /interventions         → créer intervention                │
│  PATCH /interventions/{id}   → modifier (statut, résultat_suivi) │
│  GET  /interventions/synthese→ totaux par statut/résultat        │
│  GET  /modele/metriques      → métriques depuis metrics.json     │
└──────────────────────────┬───────────────────────────────────────┘
                           │ HTTP REST (JSON)
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│              Frontend React + TypeScript + Recharts              │
│                                                                  │
│  /               Tableau de bord (KPI, graphiques)              │
│  /etudiants      Liste paginée + recherche                       │
│  /etudiants/:id  Fiche étudiant (engagement, risque, raisons)   │
│  /a-risque       Étudiants à risque (seuil ajustable, CSV)       │
│  /interventions  Suivi des interventions + synthèse              │
│  /analytique     Analyse par module/cohorte                      │
│  /modele         Transparence du modèle (métriques, équité)     │
└──────────────────────────────────────────────────────────────────┘
```

---

## Composants détaillés

### 1. Data Warehouse (PostgreSQL — schéma `dwh`)

Géré par **dbt** avec deux couches :
- `staging/` : nettoyage et renommage des tables brutes
- `marts/` : tables finales (dimensions + faits)

Orchestration : **Apache Airflow** (`dbt/dags/`)

### 2. Export CSV

Script : `scripts/export_dwh_snapshot.py`
- Lecture read-only depuis PostgreSQL
- Écriture dans `backend/data/`
- Idempotent (remplacement complet, pas d'append)

### 3. Backend FastAPI

Fichiers clés :
```
backend/
├── app/
│   ├── main.py           ← point d'entrée, routers, CORS
│   ├── db.py             ← SQLite init + migration colonnes
│   ├── models_db.py      ← modèle SQLAlchemy (Intervention)
│   ├── schemas.py        ← Pydantic v2 (PredictResponse, etc.)
│   ├── risk.py           ← chargement modèle, calcul score, raisons SHAP
│   └── routers/
│       ├── etudiants.py  ← liste + fiche étudiant
│       ├── predict.py    ← /predict avec raisons/version/fenetre
│       ├── interventions.py  ← CRUD + synthèse
│       └── modele.py     ← /modele/metriques
└── ml/
    ├── train_dropout_model_v2.py ← script d'entraînement complet
    ├── model.joblib      ← modèle sérialisé (non versionné en git)
    └── metrics.json      ← métriques complètes (versionné)
```

**Principe read/write :**
- Lecture : CSV snapshots (DWH non touché en prod)
- Écriture : SQLite local (`backend/interventions.db`) pour les interventions

### 4. Modèle ML

Algorithme retenu : **GradientBoostingClassifier** (scikit-learn 1.6)
- Entraîné sur OULAD 2013 + validation temporelle 2014
- Explicabilité : SHAP TreeExplainer → raisons en français par inscription
- Fairness : AUC/TPR/FPR par genre, handicap, IMD, tranche d'âge
- Reproductible : `random_state=42` partout

### 5. Frontend React

Stack : React 19 + TypeScript + Vite + Recharts
```
frontend/src/
├── api/client.ts         ← toutes les fonctions API
├── types.ts              ← interfaces TypeScript
├── hooks/useApi.ts       ← hook générique chargement/erreur
├── components/           ← Layout, InscriptionsTable, InterventionModal, Etat
└── pages/                ← Dashboard, Students, AtRisk, StudentDetail,
                             Interventions, Analytics, Modele
```

---

## Flux de données principal

```
1. Étudiant s'inscrit → données OULAD brutes
2. ETL (Airflow + dbt) → DWH PostgreSQL nettoyé
3. export_dwh_snapshot.py → CSV dans backend/data/
4. Frontend charge /a-risque → GET /etudiants?risque_min=0.7
5. Backend lit CSV, appelle risk.py → Gradient Boosting prédit
6. SHAP génère les raisons en français → PredictResponse
7. Tuteur crée une intervention → POST /interventions → SQLite
8. Tuteur met à jour le résultat → PATCH /interventions/{id}
9. Page synthèse → GET /interventions/synthese
```

---

## Conteneurisation

```yaml
# docker-compose.yml
services:
  postgres:    # DWH PostgreSQL + dbt
  airflow:     # Orchestration ETL
  backend:     # FastAPI (port 8000)
  frontend:    # React (port 5173 dev / nginx prod)
```

---

## Sécurité

- Pas de secrets dans le dépôt git (`.gitignore` strict)
- Backend : validation Pydantic sur toutes les entrées
- SQLite interventions : valeurs de `resultat_suivi` validées côté serveur (`RESULTATS_SUIVI_VALIDES`)
- CORS restreint à l'origine frontend
- fact_engagement jamais exportée ni déployée
