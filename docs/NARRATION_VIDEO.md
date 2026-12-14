# NARRATION_VIDEO — OULAD BI Demo Soutenance PFA

Script de narration pour la démonstration vidéo (4-5 min). Pas de voix off générée — ce script sert aux sous-titres incrustés.

---

## Scène 1 — Dashboard (0:00 – 0:30)

> L'application OULAD BI est un tableau de bord décisionnel construit sur les données ouvertes de l'Open University — 28 785 étudiants uniques, 32 593 inscriptions sur 7 modules entre 2013 et 2014.
>
> Le dashboard affiche en temps réel les trois indicateurs clés : 47,2 % de réussite, 31,2 % d'abandon, 21,6 % d'échec. Le graphique en barres compare réussite, abandon et échec pour chaque module-présentation.
>
> Les TOP 3 modules à risque d'abandon : CCC 2014B à 46,4 %, CCC 2014J à 43,1 %, DDD 2014B à 39,9 %.

---

## Scène 2 — Liste des Étudiants (0:30 – 0:50)

> La page Étudiants liste les 32 593 inscriptions, triées par score de risque décroissant. Chaque ligne indique le module, la présentation, le résultat final et le score de risque ML calculé par le modèle Gradient Boosting.

---

## Scène 3 — Étudiants À Risque (0:50 – 1:10)

> La vue À risque filtre les étudiants dont le score dépasse un seuil configurable — ici 70 % — et les trie par risque décroissant. L'objectif : prioriser les interventions pédagogiques sur les profils les plus vulnérables en début de module.

---

## Scène 4 — Fiche Étudiant 88758 (1:10 – 1:50)

> L'étudiant 88758 est inscrit en CCC 2014J (risque 75 %) et CCC 2014B (risque 98 %). Les facteurs de risque sont expliqués en français grâce à SHAP TreeExplainer : absence de score d'évaluation en semaines 1-4, crédits inscrits, inactivité totale sur la plateforme VLE.
>
> La courbe d'engagement hebdomadaire confirme la déconnexion progressive de la plateforme. L'historique montre un contact email du 15 novembre 2026, statut closed.

---

## Scène 5 — Création d'Intervention (1:50 – 2:15)

> Le bouton « Créer une intervention » ouvre un formulaire : type (appel téléphonique, email, rendez-vous), note libre, statut et résultat de suivi. L'intervention est enregistrée dans une base SQLite dédiée, dissociée des données OULAD.

---

## Scène 6 — Vue Synthèse Interventions (2:15 – 2:35)

> La page Interventions centralise toutes les actions pédagogiques : 3 interventions en cours — 1 ouverte, 1 en cours, 1 clôturée. Les tuteurs peuvent modifier le statut et le résultat du suivi directement depuis cette vue.

---

## Scène 7 — Page Modèle ML (2:35 – 3:30)

> La page Modèle ML présente la carte de transparence du modèle. Performances sur split aléatoire 80/20 : AUC = 0,8254 pour le Gradient Boosting, meilleur des cinq modèles testés. F1 = 0,6269, précision = 0,7614.
>
> Validation temporelle — entraîné sur 2013, testé sur 2014 — : AUC = 0,7914, confirmant la généralisabilité inter-cohortes.
>
> Équité du modèle : l'écart le plus notable concerne la tranche d'âge 55+ (AUC ≈ 0,74 vs 0,83) en raison de la faible représentation de ce groupe dans OULAD — signalé en orange.
>
> Limites connues : les données sont limitées à l'Open University 2013-2014, la fenêtre de 4 semaines peut manquer des signaux très précoces, et le score est une probabilité historique, pas une prédiction individuelle certaine.

---

## Scène 8 — Usages Prévus et Conclusion (3:30 – 4:00)

> La model card distingue explicitement usages prévus et interdits. Prévus : prioriser les étudiants à contacter, aider les tuteurs à concentrer leur attention, repérer les modules à risque structurel. Interdits : décision automatique d'exclusion, communication du score sans accompagnement, remplacement du jugement pédagogique humain.
>
> En résumé : un pipeline complet ETL → DWH → ML → Application, 20 tests pytest PASS, dbt 28/28 PASS, AUC 0,8254 avec validation temporelle. Une démonstration honnête, avec limites explicitement documentées.

---

*Projet PFA EMSI Casablanca — DDSI — OULAD 2013-2014*
