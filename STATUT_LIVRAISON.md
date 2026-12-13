# Statut de livraison — OULAD BI v5

Date de livraison : 2026-12-13 (mise a jour v5)
Projet : Système décisionnel OULAD — PFA EMSI Casablanca (DDSI)

---

## Résumé

## v5 (2026-12-13)

| Tâche | Domaine | Statut |
|-------|---------|--------|
| TÂCHE 1 | 7 captures regenerees theme sombre | ✅ Complet |
| TÂCHE 2.1 | Relecture ablation_bootstrap_v4.py — imports/split/encodage/genre confirmes | ✅ Complet |
| TÂCHE 2.2 | 3 cles v3 marquees INVALIDE, lift_heuristique_v4 calcule (2 protocoles + bootstrap IC) | ✅ Complet |
| TÂCHE 2.3 | Coherence documents vs metrics.json — 14/14 OK | ✅ Complet |
| TÂCHE 2.4 | vitest 6/6, build OK, pytest 7 passed | ✅ Complet |
| TÂCHE 3.1 | README.md complet (badge CI, Mermaid, captures, chiffres reels, ethique) | ✅ Complet |
| TÂCHE 3.2 | .github/workflows/ci.yml (3 jobs) | ✅ Complet |
| TÂCHE 3.3 | backend/ml/experiments.jsonl (runs v2-v5) | ✅ Complet |
| TÂCHE 3.4 | docs/GITHUB_SETUP.md | ✅ Complet |
| TÂCHE 3.5 | docs/SCRIPT_DEMO_2MIN.md | ✅ Complet |
| TÂCHE 3.6 | docs/TEXTES_VALORISATION.md | ✅ Complet |
| TÂCHE 4 | README_DEPLOIEMENT.md verifie, scripts/verifier_deploiement.py 5/5 PASS | ✅ Complet |
| LIVRABLE | livraison_v5_oulad.zip 28.5 Mo (337 fichiers) | ✅ Complet |

## v4 (precedent)


|----------|---------|--------|
| TÂCHE 1 | Ablation et bootstrap sur le pipeline EXACT du modele deploye | ✅ Complet |
| TÂCHE 2 | Determinisme F1 temporel — cause identifiee, valeur fixee | ✅ Complet |
| TÂCHE 3 | Texte avertissement -> indice de risque, non calibre | ✅ Complet |
| — | Tests (pytest, vitest, build frontend) | ✅ Complet |
| — | Captures mises a jour | ✅ Complet |
| — | Documentation (MODEL_CARD.md, SORTIES_TESTS.txt) | ✅ Complet |
| — | Livrable ZIP | ✅ livraison_v4_oulad.zip (250 Mo, 350 fichiers) |
|----------|---------|--------|
| TÂCHE 1 | Ablation et bootstrap sur le pipeline EXACT du modèle déployé | ✅ Complet |
| TÂCHE 2 | Déterminisme F1 temporel — cause identifiée, valeur fixée | ✅ Complet |
| TÂCHE 3 | Texte avertissement "probabilités estimées" → "indice de risque, non calibré" | ✅ Complet |
| — | Tests (pytest, vitest, build frontend) | ✅ Complet |
| — | Captures mises à jour | ✅ Complet |
| — | Documentation (MODEL_CARD.md, SORTIES_TESTS.txt) | ✅ Complet |
| — | Livrable ZIP | ✅ livraison_v4_oulad.zip (250 Mo, 350 fichiers) |

---

## TÂCHE 1 — Ablation et bootstrap (pipeline EXACT)

| Item | Statut | Détails |
|------|--------|---------|
| Vérification AUC de référence avant ablation | ✅ | AUC aléatoire=0.8254, temporel=0.7914 — identiques au modèle déployé |
| Ablation genre, age_band, imd_band, region, highest_education | ✅ | Deux protocoles, tous chiffres dans SORTIES_TESTS.txt §12 et metrics.json |
| Ablation "sans TOUTES" | ✅ | dAUC=-0.0046 (aléatoire), -0.0004 (temporel) |
| FPR par tranche IMD (0-10% vs 90-100%) | ✅ | Calculé pour référence et "sans TOUTES" sur chaque protocole |
| Bootstrap 1000 rééchantillonnages par étudiant, graine=42 | ✅ | 1000/1000 valides sur les deux protocoles |
| IC95% AUC et Lift top 10% | ✅ | Aléatoire : AUC=[0.8140,0.8372] ; Temporel : AUC=[0.7838,0.7984] |
| IC95% différence avec heuristique | ✅ | Aléatoire : [0.0380,0.0556] N'inclut pas 0 ; Temporel : [0.0122,0.0248] N'inclut pas 0 |
| Import depuis train_dropout_model_v2.py (pas de réécriture) | ✅ | ablation_bootstrap_v4.py importe charger_csvs, construire_inscriptions, etc. |
| metrics.json mis à jour (clés ablation_v4, bootstrap_v4) | ✅ | Sections ajoutées, clés v3 préservées |

**Note :** Les v3 (ablation_variables_sensibles, bootstrap_confidence_intervals) utilisaient
un pipeline différent (LabelEncoder, sans genre) → AUC_ref v3=0.8429 ≠ 0.8254.
Ces clés v3 sont conservées dans metrics.json pour traçabilité, mais non fiables.

---

## TÂCHE 2 — Déterminisme F1 temporel

| Item | Statut | Détails |
|------|--------|---------|
| Cause de l'écart 0.6421 vs 0.6088 identifiée | ✅ | Section 4 de SORTIES_TESTS.txt = ancien pipeline LabelEncoder ; pipeline actuel = pd.get_dummies |
| n_jobs fixé à 1 (RF + permutation_importance) | ✅ | train_dropout_model_v2.py modifié (3 RF + 1 permutation_importance) |
| Deux runs identiques | ✅ | AUC=0.7914, F1=0.6088, Brier=0.1607 (runs 1 et 2 identiques) |
| metrics.json fait foi (F1=0.6088) | ✅ | SORTIES_TESTS.txt §11 documente la cause et les deux runs |

---

## TÂCHE 3 — Texte avertissement

| Item | Statut | Détails |
|------|--------|---------|
| Modele.tsx : "probabilités estimées" → "indice de risque, non calibré" | ✅ | Ligne 23 modifiée |
| MODEL_CARD.md : "Seuil de probabilité" → "Seuil de l'indice de risque" | ✅ | Ligne 124 |
| MODEL_CARD.md : limites calibration corrigées | ✅ | "Surestimation légère des probabilités" → "L'indice de risque n'est pas calibré (Δ Brier=0.0005)" |
| MODEL_CARD.md : bootstrap et ablation mis à jour avec chiffres v4 | ✅ | Sections entièrement réécrites avec valeurs réelles |
| Captures 03_a_risque.jpg + 07_modele.jpg régénérées | ✅ | 2026-12-13, frontend local (localhost:5173) |
| ENDPOINTS.md et README.md vérifiés | ✅ | Pas de mention "probabilité estimée" à corriger |

---

## Tests

| Test | Résultat | Date |
|------|----------|------|
| pytest (20 tests) | ✅ 20/20 PASS (40.12 s) | 2026-12-13 |
| vitest (6 tests, 3 fichiers) | ✅ 6/6 PASS (6.15 s) | 2026-12-13 |
| Build frontend TypeScript | ✅ Succès (7.87 kB CSS, 750.46 kB JS) | 2026-12-13 |

---

## Ce qui N'a PAS changé (respecté)

| Contrainte | Vérification |
|------------|--------------|
| DWH / ETL / Power BI non touchés | ✅ |
| fact_engagement jamais exportée | ✅ |
| Aucun secret dans le dépôt | ✅ |
| Rapport LaTeX non touché | ✅ |
| Aucun commit/push automatique | ✅ |
| Aucun chiffre inventé | ✅ Tous les nombres proviennent de sorties archivées dans SORTIES_TESTS.txt |

---

## Résultats inattendus (rapportés tels quels)

1. **Ablation imd_band (aléatoire) : dAUC=0.0000** — retirer imd_band ne change pas l'AUC au quatrième décimal. imd_band est redondant avec d'autres variables dans ce protocole. Résultat brut.

2. **Ablation region (temporel) : dAUC=+0.0023** — retirer region améliore légèrement l'AUC en temporel. Possible surapprentissage géographique sur 2013. Résultat brut.

3. **FPR IMD 0-10% > FPR IMD 90-100%** (aléatoire et temporel) — les étudiants des zones les plus défavorisées ont un taux de faux positifs plus élevé dans les deux protocoles. Résultat factuel.

4. **v3 bootstrap corrigé** — MODEL_CARD.md contenait AUC_mean=0.8427 (pipeline LabelEncoder différent). Corrigé à 0.8254 (pipeline exact). La v3 du bootstrap était incorrecte.

---

## Fichiers modifiés en v4

| Fichier | Nature de la modification |
|---------|--------------------------|
| `backend/ml/train_dropout_model_v2.py` | n_jobs=-1 → n_jobs=1 (RF + permutation_importance) |
| `backend/ml/ablation_bootstrap_v4.py` | Nouveau script ablation+bootstrap v4 |
| `backend/ml/metrics.json` | Ajout clés ablation_v4, bootstrap_v4 |
| `frontend/src/pages/Modele.tsx` | Texte avertissement mis à jour |
| `MODEL_CARD.md` | Bootstrap, ablation, seuil, calibration mis à jour |
| `SORTIES_TESTS.txt` | Sections 11 et 12 ajoutées |
| `captures/07_modele.jpg` | Capture régénérée (texte v4) |
| `captures/03_a_risque.jpg` | Capture régénérée |
| `STATUT_LIVRAISON.md` | Ce fichier (v3 → v4) |


