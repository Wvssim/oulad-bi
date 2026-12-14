# Model Card — Modèle de prédiction du décrochage (OULAD v2)

## Informations générales

| Champ | Valeur |
|-------|--------|
| Nom | Gradient Boosting — Prédiction du décrochage étudiant |
| Version | 2.0.0 |
| Date d'entraînement | 2026-12-12 |
| Auteurs | Projet PFA EMSI Casablanca — DDSI |
| Licence données | Open University Learning Analytics Dataset (OULAD) — CC BY 4.0 |
| Cadre d'utilisation | Outil d'aide à la décision pédagogique — JAMAIS de décision automatique |

---

## Objectif du modèle

Prédire, dès la **semaine 4** d'un module, si un étudiant risque de se **retirer** (`Withdrawn`) avant la fin du module.

La prédiction est utilisée pour **prioriser les interventions pédagogiques** (appels, emails, tutorat) et non pour sanctionner ou exclure.

---

## Données d'entraînement

| Propriété | Valeur |
|-----------|--------|
| Source | OULAD (Open University, UK) — données académiques 2013-2014 |
| Nombre d'inscriptions total | 32 593 |
| Nombre d'étudiants distincts | 28 785 |
| Années disponibles | 2013 (n=13 529) et 2014 (n=19 064) |
| Split principal (aléatoire) | 80 % de toutes les inscriptions par `id_etudiant` (GroupShuffleSplit, graine 42) → n_train=26 122, n_test=6 471 |
| Validation temporelle | Entraîné sur 2013 (n=13 529), testé sur 2014 (n=19 064) — protocole distinct |
| Graine de reproductibilité | 42 |

**Répartition des cibles :**

| Résultat | N | % |
|----------|---|---|
| Pass | 12 361 | 37.93 % |
| Withdrawn | 10 156 | 31.16 % |
| Fail | 7 052 | 21.64 % |
| Distinction | 3 024 | 9.28 % |

Cible binaire : `a_abandonne` = 1 si `resultat_final == 'Withdrawn'`, = 0 sinon (`Pass`, `Fail`, `Distinction`). Le modèle prédit **le retrait anticipé**, pas l'échec académique.

---

## Features utilisées

| Feature | Description |
|---------|-------------|
| `score_moyen` | Score moyen aux évaluations (semaines 1–4) |
| `credits_etudies` | Crédits inscrits au module |
| `nb_semaines_actives` | Nombre de semaines avec activité VLE (sem. 1–4) |
| `total_clics_s1_s4` | Total de clics sur les ressources VLE (sem. 1–4) |
| `nb_tentatives_precedentes` | Nombre de présentations précédentes du module |
| `imd_band` | Quintile d'indice de déprivation (zone géographique) |
| `highest_education` | Niveau d'éducation à l'entrée |
| `age_band` | Tranche d'âge |
| `genre` | Genre déclaré (M/F) |
| `situation_handicap` | Déclaration de handicap (Y/N) |

**Pas de fuite temporelle :** toutes les features sont calculées sur les semaines 1–4. Le résultat final (labels) n'est jamais visible avant la semaine de clôture.

---

## Algorithme et hyperparamètres

```
GradientBoostingClassifier(
    n_estimators=200,
    max_depth=4,
    learning_rate=0.1,
    subsample=0.8,
    random_state=42
)
```

**Comparaison des algorithmes évalués (split aléatoire 80/20) :**

| Modèle | AUC | F1 | Brier |
|--------|-----|----|-------|
| Classe majoritaire (baseline) | 0.5000 | 0.0000 | 0.2101 |
| Heuristique score<50 (baseline) | 0.7787 | 0.5823 | 0.2037 |
| Régression Logistique | 0.8006 | 0.6292 | 0.1763 |
| **Gradient Boosting ← retenu** | **0.8254** | **0.6269** | **0.1392** |
| Random Forest | 0.8136 | 0.6139 | 0.1444 |

---

## Performances

### Split aléatoire (80/20 par étudiant, graine=42)
- **AUC-ROC : 0.8254**
- F1 : 0.6269
- Brier : 0.1392

### Validation temporelle (entraîné 2013, testé 2014)
- **AUC-ROC : 0.7914** (dégradation de 0.034 — attendue, cohérente)
- F1 : 0.6088  |  Brier : 0.1607
- Particularité : module CCC uniquement dans le jeu de test 2014

### Fenêtres d'alerte (Gradient Boosting)

| Semaine max | AUC |
|-------------|-----|
| Sem. 2 | 0.7852 |
| **Sem. 4 (actuelle)** | **0.8254** |
| Sem. 6 | 0.8398 |
| Sem. 8 | 0.8534 |

### Utilité métier (lift top-k)

Modèle déployé sur le split aléatoire reconstruit (GroupShuffleSplit 80/20, graine=42, pipeline actuel). Référence originale entraînement initial (pipeline v1) : top_10 % = 0,9057.

| Seuil | N inscrits | Précision | Lift |
|-------|------------|-----------|------|
| Top 5 % | 324 | 0,9660 | 3,20 |
| Top 10 % | 647 | 0,9134 | 3,02 |
| Top 20 % | 1 294 | 0,7782 | 2,58 |

### Seuils de classement par capacité de suivi

> **Important :** ces seuils sont calculés sur les **6 471 inscriptions** du jeu de test aléatoire (toutes années confondues). Ils représentent le N-ième score le plus élevé de ce jeu de test — ils permettent de sélectionner les N inscriptions les plus risquées parmi une population de taille comparable. Ils **ne correspondent pas** à une capacité hebdomadaire de suivi ni à une cohorte spécifique. Pour une application pratique, recalculer ces seuils sur la population active du moment.

| Capacité cible | Seuil de l'indice de risque |
|----------------|----------------------|
| Top 10 inscrits | ≥ 0.969 |
| Top 25 inscrits | ≥ 0.962 |
| Top 50 inscrits | ≥ 0.957 |

---

## Calibration

- Brier avant isotonique : 0.1392
- Brier après isotonique : 0.1387
- Gain : 0.0005 < seuil retenu (0.005) → **calibration non appliquée**
- La courbe de calibration (voir `backend/ml/artifacts/calibration_gradient_boosting.png`) montre une légère surestimation des probabilités au-delà de 0.6 — comportement typique de Gradient Boosting sans calibration.

---

## Explicabilité (SHAP — TreeExplainer)

Top 3 facteurs contribuant au risque (500 inscriptions test) :

1. **Score moyen aux évaluations (0.0/100)** — le principal signal
2. **Crédits inscrits** — charge de travail
3. **Semaines avec activité VLE (sem. 1–4) = 0** — décrochage précoce visible

### Intervalles de confiance (Bootstrap — 1 000 resamples par étudiant, graine=42, pipeline EXACT du modèle déployé)

| Protocole | Métrique | Valeur obs. | IC 95 % |
|-----------|----------|-------------|---------|
| Split aléatoire | AUC | 0.8254 | [0.8140, 0.8372] |
| Split aléatoire | Lift top-10 % | 3.0195 | [2.9126, 3.1423] |
| Split aléatoire | ΔAUC (modèle − heuristique) | 0.0467 | [0.0380, 0.0556] |
| Split temporel | AUC | 0.7914 | [0.7838, 0.7984] |
| Split temporel | Lift top-10 % | 2.7223 | [2.6647, 2.7848] |
| Split temporel | ΔAUC (modèle − heuristique) | 0.0187 | [0.0122, 0.0248] |

L'IC 95 % du ΔAUC exclut 0 sur les deux protocoles → l'avantage du modèle sur l'heuristique est statistiquement détectable. 1 000/1 000 resamples valides.

---

## Équité

| Dimension | Écart AUC max | Alerte |
|-----------|---------------|--------|
| age_band | 0.0837 | ⚠️ Notable (55+ : AUC=0.74 vs 0.83) |
| situation_handicap | 0.0328 | — |
| imd_band | **0.0463** | ⚠️ Notable (> 0.05 → à surveiller) |
| genre | **0.0278** | — |

**Note :** les étudiants de 55 ans et plus sont très peu représentés (n=42 dans le jeu de test). La performance plus faible sur ce groupe est cohérente avec la faible représentation. Ce groupe doit bénéficier d'une attention particulière lors des interventions.

### Ablation des variables sensibles

Entraînement sans chaque groupe de variables sensibles — pipeline EXACT du modèle déployé (pd.get_dummies, graine=42, GradientBoosting n_estimators=200, max_depth=4).

**Split aléatoire (GroupShuffleSplit 80/20 par étudiant)**

| Variables exclues | AUC | dAUC | Lift 5 % | Lift 10 % | Lift 20 % | FPR IMD 0-10 % | FPR IMD 90-100 % |
|-------------------|-----|------|----------|-----------|-----------|----------------|------------------|
| Référence (toutes vars) | 0.8254 | — | 3.1997 | 3.0195 | 2.5738 | 0.1377 | 0.0275 |
| Sans `genre` | 0.8229 | −0.0025 | 3.1584 | 3.0092 | 2.5764 | 0.1354 | 0.0275 |
| Sans `age_band` | 0.8246 | −0.0008 | 3.1687 | 2.9989 | 2.5764 | 0.1400 | 0.0300 |
| Sans `imd_band` | 0.8254 | 0.0000 | 3.1893 | 3.0092 | 2.5867 | 0.1400 | 0.0300 |
| Sans `region` | 0.8245 | −0.0009 | 3.1584 | 2.9783 | 2.5841 | 0.1422 | 0.0325 |
| Sans `highest_education` | 0.8232 | −0.0022 | 3.2100 | 3.0092 | 2.5893 | 0.1377 | 0.0250 |
| Sans toutes | 0.8208 | −0.0046 | 3.1068 | 2.9783 | 2.5841 | 0.1377 | 0.0300 |

**Split temporel (train 2013, test 2014)**

| Variables exclues | AUC | dAUC | Lift 5 % | Lift 10 % | Lift 20 % | FPR IMD 0-10 % | FPR IMD 90-100 % |
|-------------------|-----|------|----------|-----------|-----------|----------------|------------------|
| Référence (toutes vars) | 0.7914 | — | 2.8294 | 2.7223 | 2.3450 | 0.1092 | 0.0802 |
| Sans `genre` | 0.7899 | −0.0015 | 2.8042 | 2.7175 | 2.3481 | 0.1075 | 0.0737 |
| Sans `age_band` | 0.7903 | −0.0011 | 2.8388 | 2.7175 | 2.3457 | 0.1118 | 0.0812 |
| Sans `imd_band` | 0.7908 | −0.0006 | 2.8420 | 2.7301 | 2.3520 | 0.1058 | 0.0634 |
| Sans `region` | 0.7937 | +0.0023 | 2.8199 | 2.7254 | 2.3568 | 0.1067 | 0.0812 |
| Sans `highest_education` | 0.7895 | −0.0019 | 2.8514 | 2.7270 | 2.3292 | 0.1220 | 0.0737 |
| Sans toutes | 0.7910 | −0.0004 | 2.8168 | 2.7160 | 2.3536 | 0.1126 | 0.0681 |

> Variations dAUC toutes < ±0.005. Retirer simultanément toutes les variables sensibles dégrade l'AUC de 0.0046 (aléatoire) et 0.0004 (temporel). Le FPR IMD 0-10 % reste supérieur au FPR IMD 90-100 % dans tous les cas — écart structurel des données, indépendant du groupe retiré. `genre` est inclus (joint depuis `dim_etudiant.csv` via `construire_inscriptions`).

---

## Données sans évaluation dans la fenêtre (Tâche 4.1)

Mesure empirique sur les 32 593 inscriptions :

| Groupe | N | Taux abandon |
|--------|---|-------------|
| Avec note en sem. 1-4 | 20 819 (63.9 %) | 19.3 % |
| **Sans note en sem. 1-4** | **11 774 (36.1 %)** | **52.1 %** |

L'absence de note est un signal fort (+32.8 pp). Elle est intégrée via la feature booléenne `aucune_soumission` (valeur explicite, non imputée). Le modèle peut donc distinguer les étudiants "inactifs" des étudiants "actifs mais peu performants".

---

## Effet du module CCC sur l'AUC temporelle (Tâche 4.2)

Le module CCC est présent uniquement dans le jeu de test 2014 (absent de l'entraînement 2013). On pouvait supposer que son absence à l'entraînement dégrade l'AUC temporelle.

Test : même modèle (entraîné sur 2013), deux populations de test distinctes :

| Population | n | AUC |
|-----------|---|-----|
| Tout 2014 (avec CCC) | 19 064 | 0.7950 |
| 2014 sans module CCC | 14 630 | 0.7972 |

Différence observée : −0.0022 (CCC dégrade légèrement l'AUC).  
Bootstrap percentile IC95 sur la différence (n=1 000, graine=42) : **[−0.0053, +0.0011]**.  
L'IC inclut 0 → **l'effet CCC n'est pas établi statistiquement.**

La dégradation de l'AUC temporelle (0.8254 → 0.7914, −0.034) est donc cohérente avec un décalage inter-annuel général, et non spécifiquement explicable par le module CCC.

---

## Utilité métier — simulation (Tâche 3)

Simulation sur les deux splits avec 4 stratégies × seuils proportionnels ∈ {top 1 %, 2 %, 5 %, 10 %}. Bootstrap **apparié par étudiant** (n=1 000, graine=42), IC percentile. Heuristique : précision moyennée sur 100 perturbations aléatoires (neutralise les ex-æquo). `file_action` = modèle après exclusion des 20 % en tête selon l'heuristique (simule les étudiants déjà suivis). Critère établi : IC exclut 0 **ET** diff\_obs appartient à l'IC.

Métrique : **précision\@top‑pct** = proportion de vrais abandons parmi le top pct% de la cohorte de test.

**Split aléatoire (GroupShuffleSplit 80/20, n_test=6 471, taux abandon=30.2 %) :**

| Seuil | K approx. | Aléatoire | Heuristique | Modèle | File d'action | Diff (mod−heur) | IC95 | Établi |
|-------|-----------|-----------|-------------|--------|---------------|-----------------|------|--------|
| Top 1 % | ~65 | 0.302 | 0.764 | 1.000 | 0.708 | +0.236 | [0.146, 0.325] | ✅ Oui |
| Top 2 % | ~129 | 0.302 | 0.798 | 0.984 | 0.667 | +0.186 | [0.136, 0.268] | ✅ Oui |
| Top 5 % | ~324 | 0.302 | 0.785 | 0.966 | 0.590 | +0.181 | [0.137, 0.221] | ✅ Oui |
| Top 10 % | ~647 | 0.302 | 0.818 | 0.913 | 0.507 | +0.096 | [0.071, 0.119] | ✅ Oui |

**Split temporel (train 2013 → test 2014, n_test=19 064, taux abandon=33.8 %) :**

| Seuil | K approx. | Aléatoire | Heuristique | Modèle | File d'action | Diff (mod−heur) | IC95 | Établi |
|-------|-----------|-----------|-------------|--------|---------------|-----------------|------|--------|
| Top 1 % | ~191 | 0.338 | 0.785 | 0.974 | 0.712 | +0.189 | [0.133, 0.248] | ✅ Oui |
| Top 2 % | ~381 | 0.338 | 0.764 | 0.966 | 0.674 | +0.202 | [0.165, 0.241] | ✅ Oui |
| Top 5 % | ~953 | 0.338 | 0.793 | 0.954 | 0.569 | +0.161 | [0.134, 0.184] | ✅ Oui |
| Top 10 % | ~1 906 | 0.338 | 0.840 | 0.919 | 0.502 | +0.079 | [0.065, 0.092] | ✅ Oui |

L'avantage du modèle sur l'heuristique est **établi (IC95 exclut 0, diff\_obs ∈ IC) à tous les seuils** sur les deux splits. Résultats archivés dans `backend/ml/metrics.json` section `simulation_utilite`.

---

## Limites connues

1. Données OULAD uniquement (Open University, UK, 2013-2014) — généralisation à d'autres institutions non évaluée.
2. Semaine 4 uniquement : signaux très précoces peuvent manquer pour certains modules courts.
3. Étudiants de 55 ans et plus sous-représentés : AUC plus faible.
4. Pas de données de contexte non observables (difficultés financières, santé, contraintes familiales).
5. L'indice de risque n'est pas calibré (calibration isotonique non retenue, Δ Brier=0.0005) : il ne représente pas une probabilité d'abandon estimée, mais un score de classement — voir `calibration_gradient_boosting.png`.
6. Module CCC : absent de l'entraînement 2013 — l'effet sur l'AUC temporelle a été testé et n'est **pas établi statistiquement** (IC95 de la différence inclut 0, voir section ci-dessus).

---

## Usages prévus et interdits

**Prévus ✓**
- Prioriser les étudiants à contacter en début de module
- Aider les tuteurs à concentrer leur attention
- Repérer les modules à risque structurellement élevé

**Interdits ✗**
- Décision automatique d'exclusion ou de sanction
- Communication du score à l'étudiant sans accompagnement humain
- Remplacement du jugement pédagogique
- Déploiement sur des données d'institutions très différentes sans réentraînement

---

## Reproductibilité

```bash
python backend/ml/train_dropout_model_v2.py
```

Produit : `backend/ml/model.joblib`, `backend/ml/metrics.json`, 7 figures PNG.
Toutes les sorties réelles sont archivées dans `SORTIES_TESTS.txt`.

