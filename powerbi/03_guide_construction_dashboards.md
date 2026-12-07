# Guide de construction — 4 pages de tableaux de bord

À suivre une fois le modèle connecté (`01_connexion_et_modele.md`) et les
mesures créées (`02_mesures_dax.md`). Chaque page reprend l'esprit du
dashboard local (`apercu/index.html`), mais avec les visuels natifs Power BI
et des données **vivantes** (connectées à PostgreSQL), pas un instantané figé.

---

## Page 1 — Vue d'ensemble

**Cartes KPI** (visuel "Carte") en haut, une par mesure :
`[Nb Etudiants Uniques]`, `[Nb Inscriptions]`, `[Taux de Reussite]`,
`[Score Moyen]`, `[Taux de Retard]`.

**Graphique en anneau** : légende = `fact_resultat[resultat_final]`,
valeurs = `[Nb Inscriptions]`.

**Segments (slicers)** à ajouter en haut de page, communs à tout le rapport
(onglet **Format du rapport → Synchroniser les segments** si on veut qu'ils
s'appliquent aux 4 pages) : `dim_module[code_module]`, `dim_module[annee]`.

---

## Page 2 — Réussite et abandon

**Histogramme empilé horizontal** : axe = `dim_module[code_module]`,
légende = `fact_resultat[resultat_final]`, valeurs = `[Nb Inscriptions]`.

**3 histogrammes empilés** (côte à côte) :
- axe = `fact_resultat[age_band]`
- axe = `dim_etudiant[genre]`
- axe = `dim_etudiant[situation_handicap]`
— légende et valeurs identiques au premier graphique.

**Carte** : `[Taux d'Abandon]`, avec une **règle de mise en forme
conditionnelle** (rouge si > 30 %) pour repérer vite les présentations à
risque.

---

## Page 3 — Engagement

**Graphique en aires** : axe = `dim_temps[jour]`, valeurs = `[Total Clics]`.
Filtrer l'axe sur une plage raisonnable (ex. -30 à 270) via un segment sur
`dim_temps[jour]`.

**Histogramme** : axe = `fact_resultat[resultat_final]`,
valeurs = `[Clics Moyens selon Resultat]` (la mesure `TREATAS`
du fichier `02_mesures_dax.md`).

**Courbe par semaine** (utilise l'agrégat, plus rapide) : axe =
`agg_engagement_semaine[semaine]`, valeurs =
`[Clics Moyens par Semaine (agrege)]`, légende = `dim_module[code_module]`
pour comparer les modules entre eux.

---

## Page 4 — Évaluations

**Cartes** : `[Score Moyen]`, `[Score Median]`, `[Taux de Retard]`.

**Histogramme de distribution des scores** : il faut d'abord créer une
colonne calculée dans `fact_evaluation` (les tranches ne sont pas encore
dans le modèle) :

```dax
Tranche Score =
VAR Score = fact_evaluation[score]
RETURN IF(ISBLANK(Score), BLANK(), FLOOR(Score, 10))
```

Puis : axe = `fact_evaluation[Tranche Score]` (trié croissant),
valeurs = `COUNTROWS(fact_evaluation)`.

**Tableau détaillé** : `dim_evaluation[type_evaluation]`,
`dim_evaluation[ponderation]`, `[Nb Soumissions]`, `[Taux de Retard]`
— un contrôle utile pour retrouver l'anomalie du module GGG (voir
`docs/qualite/rapport_controles_qualite.md`, contrôle C6).

---

## Astuce : si une liste déroulante de champs est vide

Si une table (ex. `agg_engagement_semaine`) n'apparaît pas dans la liste
des champs, c'est qu'elle n'a pas ete importee à l'étape 1
(`01_connexion_et_modele.md`) — retourner dans
**Transformer les données → Gérer les paramètres** ou recharger la
connexion pour l'ajouter.
