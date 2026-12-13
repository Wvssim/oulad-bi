# Data Card — OULAD (Open University Learning Analytics Dataset)

## Identification

| Champ | Valeur |
|-------|--------|
| Nom | OULAD — Open University Learning Analytics Dataset |
| Source | Open University, Royaume-Uni |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| URL officielle | https://analyse.kmi.open.ac.uk/open_dataset |
| Citation | Kuzilek J., Hlosta M., Zdrahal Z. (2017). Open University Learning Analytics Dataset. Scientific Data 4:170171 |
| Années couvertes | 2013 B (octobre 2013), 2014 B (octobre 2014) |

---

## Description générale

OULAD contient des données anonymisées de l'Open University britannique sur :
- Les **étudiants** et leurs caractéristiques démographiques
- Les **modules** (appelés "cours" dans OULAD) et leurs présentations
- Les **inscriptions** et résultats finals
- Les **évaluations** (notes aux devoirs/examens)
- L'**engagement VLE** (Virtual Learning Environment) : clics hebdomadaires sur les ressources

---

## Tables et volumes

### Données brutes OULAD

| Table | Lignes | Description |
|-------|--------|-------------|
| `studentInfo` | 32 593 | Caractéristiques par inscription (1 ligne par étudiant × module) |
| `studentRegistration` | 32 593 | Dates d'inscription et de retrait |
| `studentAssessment` | 173 912 | Notes aux évaluations |
| `assessments` | 206 | Définition des évaluations par module |
| `vle` | 6 364 | Ressources VLE disponibles |
| `studentVle` | 10 655 280 | Clics des étudiants sur les ressources VLE |
| `courses` | 22 | Modules × présentations |

### Tables DWH (après transformation dbt)

| Table | Lignes | Description |
|-------|--------|-------------|
| `dim_etudiant` | 28 785 | 1 ligne par étudiant unique |
| `dim_module` | 22 | 1 ligne par module × présentation |
| `fact_resultat` | 32 593 | 1 inscription par étudiant × module |
| `fact_evaluation` | 173 912 | Notes aux évaluations |
| `agg_engagement_semaine` | 2 798 266 | Engagement agrégé par étudiant × module × semaine |

---

## Variables clés

### Caractéristiques étudiant (par inscription)

| Variable | Type | Valeurs | Notes |
|----------|------|---------|-------|
| `id_etudiant` | entier | — | Anonymisé |
| `code_module` | catégoriel | AAA, BBB, CCC, DDD, EEE, FFF, GGG | 7 modules |
| `code_presentation` | catégoriel | 2013B, 2014B | Présentation |
| `genre` | binaire | M, F | — |
| `region` | catégoriel | 13 régions UK | — |
| `highest_education` | ordinal | 5 niveaux | De "No formal quals" à "Post Graduate Qualification" |
| `imd_band` | ordinal | 10 quintiles (0-10% … 90-100%) | Index of Multiple Deprivation |
| `age_band` | catégoriel | 0-35, 35-55, 55<= | — |
| `nb_tentatives_precedentes` | entier | 0–6 | Redoublements |
| `situation_handicap` | binaire | Y, N | Déclaration de handicap |
| `credits_etudies` | entier | 30–360 | Crédits du module |
| `resultat_final` | catégoriel | Pass, Fail, Withdrawn, Distinction | Variable cible |

### Résultats finals

| Résultat | N | % |
|----------|---|---|
| Pass | 12 361 | 37.93 % |
| Withdrawn | 10 156 | 31.16 % |
| Fail | 7 052 | 21.64 % |
| Distinction | 3 024 | 9.28 % |
| **Total** | **32 593** | **100 %** |

---

## Qualité des données

Résultats des contrôles (`python scripts/qualite_donnees.py` — 2026-12-12) :
- **37 contrôles passés ✅**
- **2 avertissements ⚠️** (valeurs `imd_band='?'` traitées comme manquantes dans le modèle)
- **0 échecs critiques**

Principaux points :
- Clés primaires : toutes non-nulles et uniques
- Intégrité référentielle : aucun orphelin entre les tables
- Résultats finals : uniquement Pass/Fail/Withdrawn/Distinction
- `imd_band` : quelques valeurs '?' (IMD inconnu) — traitement comme manquantes

---

## Limitations connues

1. **Période limitée** : données 2013-2014 uniquement. Les comportements étudiants peuvent avoir évolué (notamment depuis la pandémie COVID-19).
2. **Périmètre géographique** : Open University britannique. Généralisation à d'autres pays/institutions non validée.
3. **Anonymisation forte** : les identifiants étudiants sont arbitraires, sans lien avec d'autres systèmes.
4. **IMD britannique** : l'indice de déprivation est spécifique au système britannique et non transférable directement.
5. **VLE limité** : seul l'engagement sur les ressources VLE de l'OU est mesuré — pas les interactions hors-plateforme.
6. **Sous-représentation des 55+** : seulement ~200 étudiants dans cette tranche d'âge.
7. **Pas de données de contexte** : santé, emploi, situation familiale non disponibles.

---

## Considérations éthiques

- Les données sont entièrement anonymisées par l'Open University avant diffusion publique.
- Aucune réidentification n'est possible ni tentée dans ce projet.
- L'utilisation respecte la licence CC BY 4.0.
- Le modèle entraîné sur ces données présente un **biais notable sur les étudiants de 55 ans et plus** (AUC 0.74 vs 0.83) — voir MODEL_CARD.md.
- L'outil est conçu comme aide à la décision pédagogique, jamais comme outil de sanction.

---

## Reproductibilité

Les CSV exportés sont disponibles dans `backend/data/` :
- `dim_etudiant.csv`, `dim_module.csv`, `fact_resultat.csv`, `fact_evaluation.csv`, `agg_engagement_semaine.csv`

Script de contrôle qualité : `scripts/qualite_donnees.py`
Rapport automatique : `QUALITE_DONNEES.md`
