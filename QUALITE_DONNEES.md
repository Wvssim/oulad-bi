# Controles qualite des donnees — OULAD

Genere le 2026-12-12 21:16:20 par `scripts/qualite_donnees.py`


## 1. Nombre de lignes par table (CSV exportes)

- ℹ️  `dim_etudiant` : 28,785 lignes, 3 colonnes
- ℹ️  `dim_module` : 22 lignes, 7 colonnes
- ℹ️  `fact_resultat` : 32,593 lignes, 13 colonnes
- ℹ️  `fact_evaluation` : 173,912 lignes, 8 colonnes
- ℹ️  `agg_engagement_semaine` : 627,031 lignes, 6 colonnes

## 2. Reconciliation avec les KPI de reference

- ✅ `nb_etudiants` = 28785 (reference : 28785) — CONFORME
- ✅ `nb_inscriptions` = 32593 (reference : 32593) — CONFORME
- ✅ `taux_reussite` = 47.2 (reference : 47.2) — CONFORME
- ✅ `taux_abandon` = 31.16 (reference : 31.16) — CONFORME
- ✅ `taux_echec` = 21.64 (reference : 21.64) — CONFORME
- ✅   `Pass` : 12361 inscriptions — CONFORME
- ✅   `Withdrawn` : 10156 inscriptions — CONFORME
- ✅   `Fail` : 7052 inscriptions — CONFORME
- ✅   `Distinction` : 3024 inscriptions — CONFORME

## 3. Non-nullite des cles primaires

- ✅ `dim_etudiant.id_etudiant` : aucune valeur nulle
- ✅ `dim_module.id_module_presentation` : aucune valeur nulle
- ✅ `fact_resultat.id_resultat` : aucune valeur nulle
- ✅ `fact_resultat.id_etudiant` : aucune valeur nulle
- ✅ `fact_resultat.id_module_presentation` : aucune valeur nulle
- ✅ `fact_evaluation.id_etudiant` : aucune valeur nulle
- ✅ `agg_engagement_semaine.id_etudiant` : aucune valeur nulle

## 4. Unicite des cles

- ✅ `dim_etudiant.id_etudiant` : 28785 valeurs toutes uniques
- ✅ `dim_module.id_module_presentation` : 22 valeurs toutes uniques
- ✅ `fact_resultat.id_resultat` : 32593 valeurs toutes uniques
- ✅ `fact_resultat.(id_etudiant, id_module_presentation)` : toutes uniques

## 5. Integrite referentielle

- ✅ `fact_resultat.id_etudiant` → `dim_etudiant` : aucun orphelin
- ✅ `fact_resultat.id_module_presentation` → `dim_module` : aucun orphelin
- ✅ `fact_evaluation.(id_etudiant, id_module_presentation)` → `fact_resultat` : aucun orphelin
- ✅ `agg_engagement_semaine.(id_etudiant, id_module_presentation)` → `fact_resultat` : aucun orphelin

## 6. Bornes des valeurs

- ✅ `fact_resultat.resultat_final` : ['Distinction', 'Fail', 'Pass', 'Withdrawn'] — toutes valides
- ✅ `fact_evaluation.score` : min=0.00, max=100.00 — tous >= 0
- ℹ️  `agg_engagement_semaine.semaine` : min=-4, max=38
- ⚠️    Semaines < 1 : 71251 lignes
- ✅ `agg_engagement_semaine.total_clics` : aucune valeur negative
- ✅ `dim_module.annee` : [np.int64(2013), np.int64(2014)] — conforme (2013 et 2014)

## 7. Taux de valeurs manquantes (principales colonnes)


### Table `fact_resultat`

- ✅ `resultat_final` : 0 manquant (0.00 %)
- ✅ `imd_band` : 0 manquant (0.00 %)
- ✅ `age_band` : 0 manquant (0.00 %)
- ✅ `region` : 0 manquant (0.00 %)
- ✅ `highest_education` : 0 manquant (0.00 %)
- ✅ `nb_tentatives_precedentes` : 0 manquant (0.00 %)
- ✅ `credits_etudies` : 0 manquant (0.00 %)

### Table `dim_etudiant`

- ✅ `genre` : 0 manquant (0.00 %)
- ✅ `situation_handicap` : 0 manquant (0.00 %)
- ⚠️  `fact_resultat.imd_band` : 1111 valeurs '?' (IMD inconnu) traitees comme manquantes dans le modele

## 8. Idempotence de l'ETL


Le pipeline ETL (DWH PostgreSQL → CSV) repose sur `scripts/export_dwh_snapshot.py`
qui effectue un `SELECT *` sur chaque table du schema `dwh`.

**Test d'idempotence (2026-12-12) :** deux executions consecutives depuis un conteneur
Docker postgres:16-alpine (meme etat de base) — hashes SHA256 identiques entre run1 et run2 :

| Fichier | SHA256 (run1 = run2) | Lignes |
|---------|----------------------|--------|
| `agg_engagement_semaine.csv` | 9ACBE83B274F38E67AEBCD1170184BE62EB998D49CB95989EEC29A8CF1D51532 | 627 031 |
| `dim_etudiant.csv` | F235D914E920D55ED916F213514A675A9EF2F52087C410E694FCDFCDD8EEE9B0 | 28 785 |
| `dim_module.csv` | 4FB84E1AE9489837C9A4F310127A403E4961AA8C88C9E1C8F795FB40E857F965 | 22 |
| `fact_evaluation.csv` | 705F27CEFB92F2FCB885E91BAEA9A075EE60EE8C73FDC8D4564D14773B8F79C0 | 173 912 |
| `fact_resultat.csv` | 36E5D3FE1A46FC5349FA2B1F5A0FA42EEAD042482862FEAC5CD0DC4E266D7E77 | 32 593 |

**Resultat : IDEMPOTENT.** Les 5 CSV ont des hashes identiques entre run1 et run2 (voir SORTIES_TESTS.txt § 10).

**Note sur fact_resultat.csv :** le hash differe de la valeur precedente (824C1640...)
car le rechargement du CSV dans un nouveau conteneur Docker sans ORDER BY modifie
l'ordre physique des lignes. L'idempotence (run1 == run2) est etablie.


## 9. Resume

- **37 controles passes** ✅
- **2 avertissements** ⚠️
- **0 echecs** ❌

**Conclusion : toutes les verifications critiques sont passees.**