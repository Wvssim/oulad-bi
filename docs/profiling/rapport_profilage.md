# Rapport de profilage des sources OULAD

Généré le 2026-12-01 12:54 avec DuckDB 1.1.3 sur les CSV bruts de `data/raw/`.

### `courses.csv` — 22 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| module_presentation_length | BIGINT | 0.00% | 7 |

### `assessments.csv` — 206 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| id_assessment | BIGINT | 0.00% | 206 |
| assessment_type | VARCHAR | 0.00% | 3 |
| date | VARCHAR | 0.00% | 75 |
| weight | DOUBLE | 0.00% | 24 |

### `vle.csv` — 6 364 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| id_site | BIGINT | 0.00% | 6 364 |
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| activity_type | VARCHAR | 0.00% | 20 |
| week_from | VARCHAR | 0.00% | 31 |
| week_to | VARCHAR | 0.00% | 31 |

### `studentInfo.csv` — 32 593 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| id_student | BIGINT | 0.00% | 28 785 |
| gender | VARCHAR | 0.00% | 2 |
| region | VARCHAR | 0.00% | 13 |
| highest_education | VARCHAR | 0.00% | 5 |
| imd_band | VARCHAR | 0.00% | 11 |
| age_band | VARCHAR | 0.00% | 3 |
| num_of_prev_attempts | BIGINT | 0.00% | 7 |
| studied_credits | BIGINT | 0.00% | 61 |
| disability | VARCHAR | 0.00% | 2 |
| final_result | VARCHAR | 0.00% | 4 |

### `studentRegistration.csv` — 32 593 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| id_student | BIGINT | 0.00% | 28 785 |
| date_registration | VARCHAR | 0.00% | 333 |
| date_unregistration | VARCHAR | 0.00% | 417 |

### `studentAssessment.csv` — 173 912 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| id_assessment | BIGINT | 0.00% | 188 |
| id_student | BIGINT | 0.00% | 23 369 |
| date_submitted | BIGINT | 0.00% | 312 |
| is_banked | BIGINT | 0.00% | 2 |
| score | VARCHAR | 0.00% | 102 |

### `studentVle.csv` — 10 655 280 lignes

| Colonne | Type inféré | % valeurs manquantes | Cardinalité |
|---|---|---|---|
| code_module | VARCHAR | 0.00% | 7 |
| code_presentation | VARCHAR | 0.00% | 4 |
| id_student | BIGINT | 0.00% | 26 074 |
| id_site | BIGINT | 0.00% | 6 268 |
| date | BIGINT | 0.00% | 295 |
| sum_click | BIGINT | 0.00% | 498 |
