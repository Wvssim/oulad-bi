# Script démo — 2 minutes

**Public** : jury PFA, recruteurs techniques
**Prérequis** : backend sur port 8000 et frontend sur port 5173 (déjà démarrés)

---

## 0:00 — Accroche (10 s)

> « 32 593 inscriptions, 31 % d'abandon — l'enjeu est de détecter les risques avant la semaine 5. Voici le tableau de bord. »

---

## 0:10 — Tableau de bord (/dashboard) (20 s)

Ouvrir `http://localhost:5173`.

Montrer :
- **28 785 étudiants**, 32 593 inscriptions, 47,2 % de réussite, 31,2 % d'abandon
- Graphique de répartition par module

> « Ces chiffres viennent du DWH PostgreSQL construit en Kimball, via des snapshots CSV exportés par un script Python. »

---

## 0:30 — Étudiants à risque (/a-risque) (25 s)

Cliquer sur **« Étudiants à risque »** dans la barre latérale.

Montrer :
- Seuil à 70 %, 4 508 étudiants à risque
- Tri par score décroissant

Cliquer sur un étudiant (p. ex. **88758**).

> « Le score de risque prédit dès la semaine 4. Les raisons SHAP expliquent pourquoi en français. »

---

## 0:55 — Fiche étudiant (/etudiants/:id) (25 s)

Sur la fiche :
- Montrer les **facteurs de risque SHAP** : "Aucun score d'évaluation", "Semaines actives VLE : 2 sur 4"
- Montrer la courbe d'engagement hebdomadaire (clics VLE)
- Cliquer **« Créer une intervention »** → remplir type=email, note → Créer

> « L'intervention est enregistrée dans une base SQLite dédiée, séparée du DWH. »

---

## 1:20 — Interventions (/interventions) (20 s)

Cliquer sur **« Interventions »**.

Montrer le panneau de synthèse : total, en cours, clôturées, résultats de suivi.

> « Le conseiller peut clôturer une intervention et enregistrer le résultat : joint, amélioration constatée, sans suite. »

---

## 1:40 — Transparence du modèle (/modele) (15 s)

Cliquer sur **« Modèle »**.

Montrer :
- AUC=0.8254 (aléatoire), 0.7914 (temporel), Lift top-10% = 3.0×
- Section Limites : *« indices de risque, non calibrés »*

> « La fiche modèle est transparente : deux protocoles de validation, bootstrap IC 95%, ablation des variables sensibles, section usages interdits. »

---

## 1:55 — Conclusion (5 s)

> « DWH, ETL, Power BI, API FastAPI, frontend React 19 — tout en Python et TypeScript, CI GitHub Actions. Merci. »

---

## Conseils de présentation

- Garder le navigateur en plein écran, thème sombre.
- Éviter les temps de chargement : préparer l'API et le frontend avant la démo.
- Si le backend n'est pas disponible, montrer les captures dans `captures/`.
- Ne pas montrer le terminal pendant la démo, sauf si interrogé.
