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
├── powerbi/                 # guides de connexion, mesures DAX, construction des dashboards
├── docs/
│   ├── profiling/           # rapport de profilage des sources
│   └── qualite/             # rapport des contrôles qualité C1–C8
├── tests/                   # tests de validation V1–V6 (pytest)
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
# (ou les télécharger : miroir UCI https://archive.ics.uci.edu/static/public/349)

# 4. Entrepôt PostgreSQL via Docker (aucune installation Windows)
docker run -d --name oulad-postgres `
  -e POSTGRES_USER=oulad -e POSTGRES_PASSWORD=<voir .env> -e POSTGRES_DB=oulad_dwh `
  -p 5432:5432 -v oulad_pgdata:/var/lib/postgresql/data postgres:16
```

## Reproduire le pipeline complet (étapes 2 à 10)

Dans l'ordre, une fois PostgreSQL démarré (`docker start oulad-postgres`) :

```powershell
python etl\profiling\profile_sources.py             # etape 2 : profilage
python etl\conversion\convert_to_parquet.py         # etape 3 : conversion Parquet
python scripts\initialiser_base.py                  # etape 4 : schemas raw/stg/dwh
python etl\staging\charger_staging.py               # etape 5 : staging nettoye
python etl\dimensions\charger_dimensions.py         # etape 6 : dimensions
python etl\facts\charger_faits.py                   # etape 7 : faits (dont fact_engagement partitionnee)
python etl\aggregates\charger_agregat_hebdomadaire.py  # etape 8 : agregat hebdomadaire
python etl\quality\controles_qualite.py             # etape 10 : controles qualite C1-C8
pytest tests\test_validation.py -v                  # etape 13 : tests de validation V1-V6
```

Chaque script est rejouable (idempotent) : relancer toute la chaîne depuis
le début ne duplique rien et ne casse rien (vérifié par le test V6).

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
- [x] **9. Optimisation (index, partitionnement)** — `fact_engagement` partitionnée par plage de jours (4 partitions), index sur toutes les clés de jointure des faits
- [x] **10. Contrôles de qualité (C1–C8)** — 8/8 passés
- [x] **11. Modèle Power BI** — 9 tables `dwh` importées (mode Import), 11 relations, table `Mesures` (17 mesures DAX) et colonne `Tranche Score` (`powerbi/OuladBI.pbix`)
- [x] **12. Tableaux de bord (4 pages)** — Vue d'ensemble, Réussite et abandon, Engagement, Évaluations (captures dans `powerbi/captures/`)
- [x] **13. Tests de validation (V1–V6)** — 15 tests pytest, tous passés (`tests/test_validation.py`)
- [x] **14. Documentation et déploiement** — ce README, rapports de profilage/qualité, guides Power BI

### Note sur les étapes 11–12 (Power BI)

Le modèle et les 4 pages ont été construits dans Power BI Desktop en suivant
les guides du dossier `powerbi/` (connexion PostgreSQL `localhost:5432` /
`oulad_dwh`, mode Import). Les tables importées ont été renommées sans le
préfixe de schéma (`fact_resultat` et non `dwh fact_resultat`) pour que les
mesures DAX du guide fonctionnent telles quelles. Les trois taux
(`Taux de Reussite`, `Taux d'Abandon`, `Taux de Retard`) sont au format
pourcentage ; la carte `Taux d'Abandon` passe en rouge au-dessus de 30 %.
Couleurs et disposition sont calées sur le dashboard local `apercu/index.html`
(palette bleue, fond gris clair, cartes KPI sombres en haut, grille de
graphiques dessous) via le thème `powerbi/theme_oulad.json`.

Vérifications : les KPI affichés (28 785 étudiants, 32 593 inscriptions,
47,20 % de réussite, 31,16 % d'abandon, score moyen 75,80, médiane 80,
28,36 % de retard) sont identiques aux requêtes SQL équivalentes sur `dwh`.
Mesuré avec l'Analyseur de performances de Power BI Desktop, chaque visuel
s'affiche en 100 à 400 ms (l'histogramme `Clics Moyens selon Resultat`,
basé sur `TREATAS`, est le plus lent : environ 320 ms à froid).

Le fichier `.pbix` (≈ 166 Mo, données importées) est exclu du dépôt par
`.gitignore` et dépasse la limite de 100 Mo de GitHub : il se régénère en
suivant `powerbi/01_connexion_et_modele.md`.

**Vérification visuelle (8 décembre)** : les 4 captures de `powerbi/captures/`
confirment la conformité au style de `apercu/index.html` — cartes blanches à
bordure, cartes KPI noires, étiquettes de données sur les barres. Deux
écarts mineurs restants, non bloquants : (1) les 4 barres de
`Clics Moyens selon Resultat` partagent la même teinte de bleu plutôt que
le dégradé foncé→clair utilisé ailleurs ; (2) les légendes affichent les
valeurs brutes anglaises (`Distinction`/`Fail`/`Pass`/`Withdrawn`) plutôt
que les libellés français utilisés dans le HTML.

## Contraintes fermes

- Aucun traitement temps réel : chargement par lots, complet et rejouable.
- Aucun déploiement cloud : tout tourne en local.
- Aucune donnée externe à OULAD.
- Aucun mot de passe en clair : configuration via `.env` (non versionné).
- `studentVle` n'est jamais chargé entièrement en mémoire : lecture par blocs, conversion Parquet, agrégation précoce.
