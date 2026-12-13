# Textes de valorisation — OULAD BI

## CV (1 ligne, section Projets)

**Tableau de bord décisionnel & prédiction d'abandon** | Python, React, FastAPI, PostgreSQL, dbt, Power BI | 2026
Entrepôt Kimball (32 593 inscriptions), pipeline ETL idempotent, modèle Gradient Boosting (AUC 0,83 / Lift 3,0×, bootstrap IC 95%), interface React 19 avec explication SHAP, CI GitHub Actions.

---

## CV (version courte, ATS, 80-90 mots)

Projet de fin d'études : solution décisionnelle complète sur le dataset OULAD (Open University, 32 593 inscriptions). Conception d'un entrepôt de données PostgreSQL (modèle en constellation Kimball), pipeline ETL Python idempotent, transformations dbt, tableaux de bord Power BI (4 pages, DAX). Modèle de prédiction d'abandon (Gradient Boosting, AUC 0,83, Lift top-10 % = 3,0×, bootstrap IC 95 % publié). API FastAPI + dashboard React 19 / TypeScript avec explication SHAP des prédictions. CI GitHub Actions, tests pytest et Vitest.

**Mots-clés ATS** : ETL, Data Warehouse, Kimball, Python, SQL, dbt, Airflow, FastAPI, React, TypeScript, Machine Learning, scikit-learn, SHAP, Power BI, DAX, PostgreSQL, CI/CD, GitHub Actions

---

## LinkedIn (section Expérience ou Projets, ~200 mots)

**Projet de Fin d'Année — Tableau de bord décisionnel et prédiction d'abandon universitaire**
_EMSI Casablanca · Jan 2026 – Déc 2026_

Conception et réalisation d'une solution décisionnelle complète sur le jeu de données OULAD (Open University Learning Analytics Dataset) — 32 593 inscriptions, 10,7 M de lignes d'activité VLE.

**Ce que j'ai construit :**
- Entrepôt de données PostgreSQL en modèle Kimball (constellation) : 4 dimensions, 3 faits, 1 agrégat, pipeline ETL Python idempotent (8 étapes, lecture par blocs pour les gros volumes)
- Transformations dbt-core + orchestration Airflow
- Tableau de bord Power BI (4 pages, 17 mesures DAX)
- Modèle ML de prédiction d'abandon : Gradient Boosting, **AUC 0,83** (aléatoire) / 0,79 (temporel), **Lift top-10 % = 3,0×** (IC 95 % bootstrap : [2,91 ; 3,14])
- API REST FastAPI + interface React 19 / TypeScript : tableau de bord, fiche étudiant avec raisons SHAP, suivi des interventions pédagogiques
- CI GitHub Actions (pytest + Vitest + build)

**Ce que j'ai appris :** rigueur sur la fuite de données temporelle, validation bootstrap, équité algorithmique (ablation par groupe sensible), déploiement Render/Vercel.

🔗 [github.com/Wvssim/oulad-bi](https://github.com/Wvssim/oulad-bi)

---

## Résumé de présentation orale (30 s)

> « J'ai conçu une solution décisionnelle complète sur un dataset universitaire réel de 32 000 inscriptions. Le cœur est un entrepôt PostgreSQL en Kimball, alimenté par un pipeline ETL Python idempotent. Par-dessus, un tableau de bord React avec une API FastAPI prédit le risque d'abandon dès la semaine 4 — AUC 0,83, lift trois fois supérieur à une heuristique naïve, avec bootstrap pour quantifier l'incertitude. J'ai aussi publié une fiche modèle transparente avec l'ablation des variables sensibles et une section usages interdits. »

---

## Réponses aux questions fréquentes d'entretien

**"Quelle est l'AUC et comment l'interprétez-vous ?"**
> 0,8254 sur un split aléatoire, 0,7914 sur un split temporel (train 2013, test 2014). La dégradation de 0,034 est attendue et cohérente avec le shift de distribution. L'IC bootstrap 95 % exclut 0 pour ΔAUC modèle−heuristique : la supériorité du modèle est statistiquement significative.

**"Avez-vous vérifié les biais ?"**
> Oui : ablation par groupe sensible (genre, IMD, âge, région, niveau d'éducation). Supprimer toutes ces variables simultanément dégrade l'AUC de seulement 0,005. Le FPR est structurellement plus élevé sur les bandes IMD basses — c'est une propriété des données, pas du modèle. La fiche modèle documente les usages interdits.

**"Comment gérez-vous les 10 millions de lignes studentVle ?"**
> Lecture par blocs (chunks), conversion Parquet, agrégation précoce dans PostgreSQL. `fact_engagement` n'est jamais exportée entièrement ; l'application lit des agrégats hebdomadaires préalablement calculés.
