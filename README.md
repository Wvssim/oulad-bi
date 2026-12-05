# OULAD BI — Entrepôt de données et tableaux de bord

Projet de Fin d'Année — 5ᵉ année filière DDSI, EMSI Casablanca.

- **Binôme** : Wassim Lazim, Marouane Essadouni
- **Encadrante** : Soumia Ounacer
- **Rendu** : 22 décembre 2026
- **Thème** : suivi des performances universitaires à partir du jeu de données [OULAD](https://analyse.kmi.open.ac.uk/open_dataset) (Open University Learning Analytics Dataset).

## Objectif

Concevoir et réaliser une solution décisionnelle complète, depuis les fichiers sources jusqu'à des tableaux de bord Power BI, pour suivre la réussite, l'abandon, l'engagement et les résultats aux évaluations des étudiants.

**Contrainte technique centrale** : consolider sept tables sources (dont une de plus de 10,7 millions de lignes) dans un entrepôt fiable, reproductible et assez rapide pour des tableaux de bord interactifs, sur un portable de 16 Go de RAM — sans traitement temps réel ni déploiement cloud.

## Architecture

Quatre couches successives :

1. **Zone brute** (`data/raw`) — les sept CSV OULAD déposés tels quels, puis convertis en Parquet (`data/parquet`). Jamais modifiée.
2. **Staging** (schéma PostgreSQL `stg`) — données typées, nettoyées, dédoublonnées, colonnes dérivées.
3. **Entrepôt** (schéma PostgreSQL `dwh`) — modèle dimensionnel en constellation (Kimball) : dimensions `dim_module`, `dim_etudiant`, `dim_evaluation`, `dim_activite_vle`, `dim_temps` ; faits `fact_resultat`, `fact_evaluation`, `fact_engagement` ; agrégat `agg_engagement_semaine`.
4. **Restitution** — modèle Power BI connecté à `dwh` en mode Import, mesures DAX, 4 pages de tableaux de bord.

## Stack technique

| Élément | Choix |
|---|---|
| Entrepôt | PostgreSQL |
| ETL | Python (lecture par blocs) + SQL |
| Exploration / profilage | DuckDB sur CSV et Parquet |
| Transformations | dbt-core (adaptateur PostgreSQL) |
| Restitution | Power BI Desktop (Import), DAX |
| Versionnement | Git / GitHub |

## Arborescence du dépôt

```
oulad-bi/
├── config/                  # fichier de configuration (config.example.yaml → config.yaml, non versionné)
├── data/
│   ├── raw/                 # zone brute : CSV OULAD (non versionnés, déposés localement)
│   ├── parquet/             # conversion Parquet des gros fichiers (studentVle)
│   └── rejects/             # lignes écartées par l'ETL, avec motif
├── sql/
│   ├── raw/                 # création du schéma raw
│   ├── stg/                 # création du schéma staging
│   └── dwh/                 # création du schéma entrepôt (dimensions, faits, agrégats)
├── etl/
│   ├── profiling/           # profilage DuckDB (étape 2)
│   ├── conversion/          # conversion CSV → Parquet par blocs (étape 3)
│   ├── staging/             # chargement et nettoyage du staging (étape 5)
│   ├── dimensions/          # chargement des dimensions (étape 6)
│   ├── facts/               # chargement des faits (étape 7)
│   ├── aggregates/          # agrégat hebdomadaire d'engagement (étape 8)
│   └── quality/             # contrôles qualité C1–C8 (étape 10)
├── dbt/                     # projet dbt-core (transformations stg → dwh)
├── powerbi/                 # modèle Power BI (.pbix), documentation des mesures DAX
├── docs/
│   └── profiling/           # rapport de profilage des sources
├── tests/                   # tests de validation V1–V6
├── scripts/                 # orchestration : reconstruction complète en une commande
├── logs/                    # journaux d'exécution de l'ETL
├── .env.example             # modèle des variables de connexion (secrets)
├── config/config.example.yaml  # modèle du fichier de configuration
└── requirements.txt         # dépendances Python
```

## Jeu de données source

Sept fichiers CSV (dates en jours relatifs au début de la présentation, négatives possibles) :

| Table | Grain | Volume |
|---|---|---|
| `courses` | module × présentation | 22 |
| `assessments` | une évaluation | 206 |
| `vle` | une ressource | 6 364 |
| `studentInfo` | étudiant × module × présentation | 32 593 |
| `studentRegistration` | étudiant × module × présentation | 32 593 |
| `studentAssessment` | étudiant × évaluation | 173 912 |
| `studentVle` | étudiant × ressource × jour | 10 655 280 |

## Installation

```powershell
# 1. Environnement Python
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Configuration
copy config\config.example.yaml config\config.yaml
copy .env.example .env
# puis renseigner .env avec les identifiants PostgreSQL locaux

# 3. Déposer les 7 CSV OULAD dans data\raw\
```

## Aperçu rapide (hors étapes officielles)

En attendant l'entrepôt PostgreSQL et Power BI (étapes 4 à 12), un aperçu
visuel local des indicateurs clés (réussite/abandon, engagement, scores) est
disponible sans serveur ni dépendance réseau :

```powershell
python etl\profiling\profile_sources.py      # étape 2
python etl\conversion\convert_to_parquet.py  # étape 3
python scripts\build_dashboard_data.py       # agrégats DuckDB -> JSON
python scripts\generer_apercu_local.py       # génère apercu\index.html
```

Ouvrir ensuite `apercu/index.html` directement dans un navigateur (double-clic).
C'est une vue intermédiaire, pas le livrable final : elle lit un instantané
figé des CSV bruts, pas l'entrepôt vivant.

## Avancement

Suivi des 14 étapes du cahier des charges :

- [x] **1. Structure du dépôt et configuration**
- [x] **2. Profilage des sources (DuckDB)**
- [x] **3. Conversion en Parquet**
- [x] **4. Création de la base (schémas raw / stg / dwh)**
- [x] **5. Chargement du staging**
- [x] **6. Chargement des dimensions**
- [x] **7. Chargement des faits**
- [x] **8. Agrégat hebdomadaire**
- [ ] 9. Optimisation (index, partitionnement) — index déjà en place sur les faits, partitionnement restant
- [x] **10. Contrôles de qualité (C1–C8)**
- [ ] 11. Modèle Power BI
- [ ] 12. Tableaux de bord (4 pages)
- [ ] 13. Tests de validation (V1–V6)
- [ ] 14. Documentation et déploiement

## Contraintes fermes

- Aucun traitement temps réel : chargement par lots, complet et rejouable.
- Aucun déploiement cloud : tout tourne en local.
- Aucune donnée externe à OULAD.
- Aucun mot de passe en clair : configuration via `.env` (non versionné).
- `studentVle` n'est jamais chargé entièrement en mémoire : lecture par blocs, conversion Parquet, agrégation précoce.
