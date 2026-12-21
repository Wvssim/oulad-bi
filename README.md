# OULAD BI — Tableau de bord de suivi académique et prédiction d'abandon

[![CI](https://github.com/Wvssim/oulad-bi/actions/workflows/ci.yml/badge.svg)](https://github.com/Wvssim/oulad-bi/actions/workflows/ci.yml)

## Démo

![Aperçu de l'application](demo/demo.gif)

▶ [Voir la démo complète (MP4)](demo/demo.mp4)

---

Projet de Fin d'Année — 5ᵉ année filière DDSI, EMSI Casablanca.

- **Binôme** : Wassim Lazim, Marouane Essadouni
- **Encadrante** : Soumaia Ounacer
- **Rendu** : 22 décembre 2026
- **Jeu de données** : [OULAD](https://analyse.kmi.open.ac.uk/open_dataset) (Open University Learning Analytics Dataset)

---

## Problème métier

Une université ouverte dispose de données d'apprentissage en ligne pour **28 785 étudiants** répartis sur **32 593 inscriptions**. Ces étudiants étudient à distance, sans présence physique : les seuls signaux précoces disponibles sont leurs connexions à la plateforme VLE et leurs résultats aux premières évaluations. **31 % abandonnent** avant la fin du module.

L'objectif est de **détecter les risques d'abandon avant la semaine 5** afin que les conseillers pédagogiques puissent intervenir à temps. Sans modèle, un conseiller qui contacterait au hasard 10 % des étudiants toucherait en proportion 10 % des futurs abandons. Avec le modèle déployé, ce taux de détection passe à **3,0× la baseline** (top-10 %, split aléatoire, IC 95 % bootstrap : [2,91 ; 3,14]).

---

## Chiffres clés (mesurés sur données réelles)

| Indicateur | Valeur |
|---|---|
| Étudiants distincts | **28 785** |
| Inscriptions | **32 593** |
| Taux de réussite | **47,2 %** |
| Taux d'abandon | **31,2 %** |
| AUC (split aléatoire 80/20) | **0.8254** IC 95 % [0.814 ; 0.837] |
| AUC (split temporel 2013→2014) | **0.7914** IC 95 % [0.784 ; 0.798] |
| F1 (split temporel) | **0.6088** |
| Lift top-10 % (aléatoire) | **3.02** IC 95 % [2.91 ; 3.14] |
| Lift top-10 % (temporel) | **2.72** IC 95 % [2.66 ; 2.78] |
| ΔAUC modèle − heuristique (top-10 %) | +0.028 IC 95 % [0.012 ; 0.025] ne contient pas 0 |

> Tous les chiffres proviennent d'exécutions réelles (`backend/ml/metrics.json`, sections `split_aleatoire`, `split_temporel`, `bootstrap_v4`, `lift_heuristique_v4`). Aucune valeur inventée.

---

## Captures d'écran

| Tableau de bord (filtres + tri + Top 3 risque) | Étudiants | Étudiants à risque |
|---|---|---|
| ![Tableau de bord](captures/01_tableau_de_bord.jpg) | ![Étudiants](captures/02_etudiants.jpg) | ![À risque](captures/03_a_risque.jpg) |

| Fiche étudiant (raisons SHAP) | Interventions | Analytique Power BI (7 pages) |
|---|---|---|
| ![Fiche étudiant](captures/04_fiche_etudiant.jpg) | ![Interventions](captures/05_interventions.jpg) | ![Analytique](captures/06_analytique.jpg) |

| Modèle ML | Contexte | Profil à risque | Conclusion |
|---|---|---|---|
| ![Modèle](captures/07_modele.jpg) | ![Contexte](captures/06b_pbi_contexte.jpg) | ![Profil à risque](captures/06c_pbi_profil_risque.jpg) | ![Conclusion](captures/06d_pbi_conclusion.jpg) |

---

## Accès au rapport Power BI

Le rapport Power BI est embarqué dans la page **Analytique** de l'application (`/analytique`) via la variable `VITE_POWERBI_EMBED_URL` (voir `.env.example`). Il expose 7 pages narratives : Contexte → Vue d'ensemble → Réussite et abandon → Engagement → Évaluations → Profil à risque → Conclusion.

### Options d'accès public

| Option | Accès | Risque | Recommandation |
|---|---|---|---|
| **Lien `reportEmbed?autoAuth=true`** | Requiert un compte Power BI du même tenant | Visiteurs GitHub voient une page de connexion | ❌ Ne pas mettre dans le README public |
| **Publier sur le web** (`Fichier → Publier → Publier sur le web`) | Anonyme, sans connexion | Données visibles par tous — acceptable pour OULAD (jeu de données public) | ✅ Si accès public souhaité |
| **Captures statiques** (situation actuelle) | Toujours visible, aucun compte requis | Aucun | ✅ Solution retenue par défaut |

> **RLS (Row Level Security)** : technique qui filtre les données *par utilisateur authentifié* à l'intérieur d'un rapport — utile pour des données confidentielles multi-utilisateurs, pas pour rendre un rapport public ou privé. Non applicable ici.

**Pour activer l'accès public** : dans Power BI Service, ouvrir le rapport → `Fichier → Intégrer le rapport → Publier sur le web (public)` → copier l'URL iFrame générée → la placer dans `VITE_POWERBI_EMBED_URL`. Cela remplace les captures statiques par le rapport interactif dans l'application.

---

## Architecture

```mermaid
flowchart TD
    A["7 CSV OULAD\n(dont studentVle 10,7 M lignes)"] -->|ETL Python| B["Staging PostgreSQL\n(stg)"]
    B -->|SQL + dbt| C["DWH PostgreSQL\n(dwh — modèle Kimball)"]
    C -->|Import| D["Power BI\n(7 pages, DAX)"]
    C -->|export_dwh_snapshot.py| E["Snapshots CSV\n(hors fact_engagement)"]
    E -->|FastAPI| F["API REST\n(port 8000)"]
    F -->|React + Vite| G["Tableau de bord\n(port 5173)"]
    G --> H["Fiche étudiant\n(score + raisons SHAP)"]
    G --> I["Suivi interventions\n(SQLite)"]
    F -->|scikit-learn GBM| J["Prédiction abandon\n(AUC=0.8254, Lift=3.0×)"]
```

**Couches :**
1. **Zone brute** (`data/raw`) — 7 CSV OULAD, non modifiés
2. **Staging** (`stg`) — données nettoyées, dédoublonnées, typées
3. **Entrepôt** (`dwh`) — constellation Kimball : 4 dimensions, 3 faits, 1 agrégat
4. **Restitution** — Power BI (7 pages narratives) + application React/FastAPI

---

## Stack technique

| Composant | Technologie |
|---|---|
| Entrepôt de données | PostgreSQL 16, modèle Kimball |
| ETL | Python 3.12 (lecture par blocs), SQL |
| Transformations | dbt-core (adaptateur PostgreSQL) |
| Orchestration | Apache Airflow (DAG `pipeline_oulad`) |
| Exploration | DuckDB |
| Tableau de bord BI | Power BI Desktop (Import), DAX |
| API | FastAPI (Python), SQLite (interventions) |
| Frontend | React 19, Vite 8, TypeScript |
| ML | scikit-learn 1.6, XGBoost, SHAP 0.54.1 |
| Tests | pytest, Vitest |
| CI | GitHub Actions |
| Versionnement | Git / GitHub |

---

## Démo rapide (5 commandes)

```powershell
# 1. Cloner et installer
git clone https://github.com/Wvssim/oulad-bi && cd oulad-bi
python -m venv .venv && .venv\Scripts\activate && pip install -r backend\requirements.txt

# 2. Lancer l'API backend (port 8000)
cd backend && uvicorn main:app --reload

# 3. Lancer le frontend (port 5173, dans un 2ᵉ terminal)
cd frontend && npm install && npm run dev

# 4. Vérifier la santé de l'application
python scripts\verifier_deploiement.py

# 5. Lancer les tests
cd D:\oulad-bi
python -m pytest tests\ -v -k "v1"           # tests CSV (sans PostgreSQL)
cd frontend && npm run test                   # vitest (6 tests)
```

**Ouvrir** `http://localhost:5173` dans un navigateur.

> **Prérequis** : Python 3.12, Node 20+. Les snapshots CSV (`backend/data/`) sont inclus dans le dépôt ; aucun PostgreSQL n'est nécessaire pour l'application de tableau de bord.

---

## Jeu de données source

Sept fichiers CSV (dates en jours relatifs au début de la présentation, valeurs négatives possibles) :

| Table | Grain | Volume |
|---|---|---|
| `courses` | module × présentation | 22 |
| `assessments` | une évaluation | 206 |
| `vle` | une ressource | 6 364 |
| `studentInfo` | étudiant × module × présentation | 32 593 |
| `studentRegistration` | étudiant × module × présentation | 32 593 |
| `studentAssessment` | étudiant × évaluation | 173 912 |
| `studentVle` | étudiant × ressource × jour | 10 655 280 |

---

## Pipeline ETL complet (DWH)

Nécessite PostgreSQL (`docker-compose up -d` ou `docker run …`) et les 7 CSV dans `data/raw/` :

```powershell
python etl\profiling\profile_sources.py              # profilage DuckDB
python etl\conversion\convert_to_parquet.py          # conversion Parquet
python scripts\initialiser_base.py                   # schémas raw/stg/dwh
python etl\staging\charger_staging.py                # staging nettoyé
python etl\dimensions\charger_dimensions.py          # dimensions
python etl\facts\charger_faits.py                    # faits (fact_engagement partitionnée)
python etl\aggregates\charger_agregat_hebdomadaire.py
python etl\quality\controles_qualite.py              # contrôles C1–C8
pytest tests\test_validation.py -v                   # validation V1–V6
```

Chaque script est **idempotent** (rejouable sans doublon).

---

## Métriques ML réelles

| Split | AUC | F1 | Lift top-10 % |
|---|---|---|---|
| Aléatoire 80/20 (graine=42) | **0.8254** [0.814 ; 0.837] | 0.6269 | **3.02** [2.91 ; 3.14] |
| Temporel (2013→2014) | **0.7914** [0.784 ; 0.798] | **0.6088** | **2.72** [2.66 ; 2.78] |

Le modèle retenu est un `GradientBoostingClassifier(n_estimators=200, max_depth=4, random_state=42)` entraîné sur 4 semaines de données VLE (semaines 1–4). Voir [`MODEL_CARD.md`](MODEL_CARD.md) pour l'analyse complète (ablation, équité, SHAP, fuite de données).

---

## Limites et usages éthiques

**Ce modèle est un outil d'aide à la décision, pas une décision automatique.**

- Les scores sont des **indices de risque**, pas des probabilités calibrées. Ne jamais communiquer un score brut à un étudiant.
- Les variables sensibles (genre, IMD, age_band, region, highest_education) sont **utilisées en entrée** : un taux de faux positifs plus élevé sur un groupe est structurel (voir ablation dans `MODEL_CARD.md`), pas une décision algorithmique. L'ablation montre que les supprimer dégrade l'AUC de ≤ 0,005.
- **Usage interdit** : refuser l'inscription, réduire les crédits, établir un palmarès public, décision automatique sans humain dans la boucle.
- **Usage prévu** : identifier les étudiants à contacter en priorité pour un suivi humain bienveillant.
- Le modèle n'a été validé que sur OULAD (Open University UK, 2013–2014). Ses performances sur d'autres établissements, pays ou périodes sont inconnues.

---

## Documentation technique

| Document | Contenu |
|---|---|
| [`MODEL_CARD.md`](MODEL_CARD.md) | Fiche complète du modèle ML |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Architecture application |
| [`ENDPOINTS.md`](ENDPOINTS.md) | Référence API REST |
| [`QUALITE_DONNEES.md`](QUALITE_DONNEES.md) | Contrôles qualité C1–C8 |
| [`README_DEPLOIEMENT.md`](README_DEPLOIEMENT.md) | Déploiement Render + Vercel |
| [`DATA_CARD.md`](DATA_CARD.md) | Description du jeu de données |

---

## Structure du dépôt

```
oulad-bi/
├── backend/           # API FastAPI + modèle ML
│   ├── ml/            # entraînement, métriques, ablation, bootstrap
│   └── data/          # snapshots CSV du DWH (sans fact_engagement)
├── frontend/          # React 19 + Vite 8 + TypeScript
│   └── src/           # composants, pages, hooks
├── captures/          # 7 captures d'écran (thème sombre)
├── etl/               # pipeline ETL Python (profiling → facts → qualité)
├── dbt/               # transformations dbt-core (staging → dwh)
├── sql/               # DDL schémas raw/stg/dwh
├── powerbi/           # guides connexion, mesures DAX, captures
├── tests/             # pytest V1–V6
├── scripts/           # orchestration et vérification déploiement
├── docs/              # rapports profilage, qualité, démo, valorisation
├── .github/workflows/ # CI GitHub Actions
├── MODEL_CARD.md
├── ARCHITECTURE.md
├── ENDPOINTS.md
└── README_DEPLOIEMENT.md
```

---

## Contraintes fermes (DWH / ETL / Power BI)

- Aucun traitement temps réel : chargement par lots, complet et rejouable.
- Aucun déploiement cloud du DWH : tout tourne en local.
- Aucune donnée externe à OULAD.
- Aucun secret en clair dans le dépôt (`.env` non versionné).
- `studentVle` / `fact_engagement` : jamais chargé entièrement en mémoire, jamais exporté.
