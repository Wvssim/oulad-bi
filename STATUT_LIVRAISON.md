# STATUT_LIVRAISON — v9 — 2026-12-15

## Ce qui fonctionne

| Composant | Statut | Preuve archivée |
|-----------|--------|-----------------|
| ETL (pandas + dbt) | ✅ OPÉRATIONNEL | 28/28 tests dbt PASS (v8) |
| DWH PostgreSQL (schéma en étoile) | ✅ OPÉRATIONNEL | fact_resultat 32 593 lignes, 5 dimensions |
| Backend FastAPI | ✅ OPÉRATIONNEL | **30/30 pytest PASS** — SORTIES_TESTS.txt §6.1 |
| Frontend React/Vite | ✅ OPÉRATIONNEL | **27/27 vitest PASS** — SORTIES_TESTS.txt §6.2 |
| Modèle ML Gradient Boosting | ✅ OPÉRATIONNEL | AUC=0.8254 (aléatoire), 0.7914 (temporel) |
| Tableau de bord KPIs | ✅ OPÉRATIONNEL | 5 KPIs, bar chart, TOP 3 modules |
| File d'action hebdomadaire | ✅ OPÉRATIONNEL | /priorites, seuil + capacité K + CSV export |
| Transparence du modèle | ✅ OPÉRATIONNEL | /transparence : AUC, IC95, équité, limites |
| Power BI embed | ✅ OPÉRATIONNEL | /analytique — menu démo + mode complet |
| **Page "Comprendre le score"** | ✅ NOUVEAU v9 | /score, 6 blocs, graphique top-5% temporel |
| **Importer une cohorte** | ✅ NOUVEAU v9 | /cohorte, POST /cohorte/scorer — §6.4 |
| **Dockerfile service unique** | ✅ NOUVEAU v9 | node:22-alpine + python:3.12-slim, VITE_MODE_DEMO=lecture par défaut |
| **reentrainer.py** | ✅ NOUVEAU v9 | --donnees + --sortie, AUC 0.8254/0.7914 — §6.5 |
| **simulation_utilite.py** | ✅ CORRIGÉ v9 | Pipeline de référence, AUC vérifié — §6.7 |
| **metriques_utilite_top_k** | ✅ RESTAURÉ | precision=0.9057, lift=3.0195 (référence) |
| Simulation utilité | ✅ ARCHIVÉ | metrics.json section simulation_utilite |

## Menu démo (VITE_MODE_DEMO=lecture) — 5 items

| Route | Page |
|-------|------|
| / | Analyse (dashboard KPIs) |
| /priorites | Priorités (file d'action) |
| /score | Comprendre le score |
| /cohorte | Importer une cohorte |
| /analytique | Analytique (Power BI embed) |

## Chiffres clés vérifiés (sorties réelles archivées)

| Mesure | Valeur | Source |
|--------|--------|--------|
| AUC split aléatoire | **0,8254** | SORTIES_TESTS.txt §6.5, §6.7 |
| AUC split temporel 2013→2014 | **0,7914** | SORTIES_TESTS.txt §6.5, §6.7 |
| metriques_utilite_top_k precision@10% | **0,9057** | metrics.json (référence train_dropout_model_v2) |
| metriques_utilite_top_k lift@10% | **3,0195** | metrics.json (référence train_dropout_model_v2) |
| Inscriptions sans note semaines 1-4 | **36,1 %** (11 774 / 32 593) | SORTIES_TESTS.txt §1 |
| Taux abandon sans note vs avec note | **52,1 % vs 19,3 %** | SORTIES_TESTS.txt §1 |
| Effet CCC : IC95 bootstrap | **[−0,0060, +0,0005] → inclut 0 → non établi** | simulation_utilite.py v9 |
| /cohorte/scorer : n résultats sur exemple_cohorte.csv | **200** étudiants | SORTIES_TESTS.txt §6.4 |
| verifier_deploiement.py | **7/7 PASS** | SORTIES_TESTS.txt §6.6 |

## Corrections v9 appliquées (2026-12-15)

1. **simulation_utilite.py** — Pipeline de référence (train_dropout_model_v2.py) ; vérification AUC = 0.8254/0.7914 au démarrage (STOP si échec) ; aucun bundle déployé sur split reconstruit.
2. **metrics.json metriques_utilite_top_k** — Restaurées à precision=0.9057 / lift=3.0195 (valeurs de train_dropout_model_v2.py). La simulation ne les écrase plus.
3. **SORTIES_TESTS.txt** — Section 6 ajoutée : pytest (30), vitest (27), build VITE_MODE_DEMO=lecture, /cohorte/scorer, reentrainer.py, verifier_deploiement.py.
4. **reentrainer.py** — Schéma CSV documenté (5 fichiers DWH), option --sortie, affichage AUC comparé à la référence.
5. **Dockerfile** — VITE_MODE_DEMO="lecture" par défaut ; désactivable via --build-arg VITE_MODE_DEMO="".
6. **Layout.tsx** — Page /analytique (Power BI embed) ajoutée au menu démo (item 5).

## Ce qui n'est PAS dans cette livraison

- Rapport LaTeX (non touché)
- DWH PostgreSQL ETL (non touché)
- Power BI .pbix (non touché)
- Déploiement Railway (non poussé — commit/push à confirmer)
