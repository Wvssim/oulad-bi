# Scénario de test utilisateur — Système décisionnel OULAD

**Contexte :** Vous êtes un tuteur pédagogique utilisant le système pour la première fois.
L'application est accessible à l'adresse fournie par l'évaluateur.
Réalisez les 5 tâches suivantes dans l'ordre. L'évaluateur observe en silence.

---

## Tâche 1 — Vue d'ensemble (2 min estimées)

**Consigne :** Depuis la page d'accueil (Tableau de bord), identifiez et notez :
- Le nombre total d'étudiants dans le système
- Le taux d'abandon global (%)
- Le module ayant le taux d'abandon le plus élevé

**Critère de réussite :** Les trois valeurs sont correctement relevées.

---

## Tâche 2 — Identifier les étudiants prioritaires (3 min estimées)

**Consigne :** Dans la page « À risque », configurez le seuil de risque à **80 %** et
indiquez une capacité de suivi de **10 étudiants par semaine**. Notez :
- Le nombre total d'inscriptions au-dessus du seuil
- Le conseil affiché par l'outil

Exportez ensuite la liste au format CSV.

**Critère de réussite :** Seuil appliqué, conseil lu, fichier CSV téléchargé.

---

## Tâche 3 — Consulter la fiche d'un étudiant à risque (3 min estimées)

**Consigne :** Dans la liste « À risque » (seuil 80 %), cliquez sur le premier étudiant de la liste.
Depuis sa fiche, identifiez :
- Son score de risque
- Son engagement sur les 4 premières semaines (clics)
- S'il a déjà des interventions enregistrées

**Critère de réussite :** Les trois informations sont trouvées.

---

## Tâche 4 — Créer une intervention (3 min estimées)

**Consigne :** Depuis la page « À risque » (seuil 80 %), créez une intervention de type
**Appel téléphonique** pour l'un des étudiants de la liste. Ajoutez la note :
*« Premier contact — à rappeler si absence la semaine prochaine »*. Statut : « Ouverte ».

Une fois l'intervention créée, retrouvez-la dans la page « Interventions » et modifiez
son résultat de suivi en **« Joint »**.

**Critère de réussite :** Intervention créée et résultat de suivi mis à jour.

---

## Tâche 5 — Comprendre les limites du modèle (2 min estimées)

**Consigne :** Accédez à la page « Modèle » (via le menu de navigation).
Identifiez et notez :
- L'AUC du Gradient Boosting sur le split aléatoire
- L'AUC du même modèle sur le split temporel (2013→2014)
- La principale limite mentionnée concernant l'équité

**Critère de réussite :** Les deux valeurs d'AUC sont relevées et une limite d'équité est identifiée.

---

## Après les tâches

Répondez au questionnaire SUS fourni séparément.
L'évaluateur peut alors poser des questions ouvertes :
- Qu'est-ce qui vous a semblé le plus utile ?
- Qu'est-ce qui vous a posé problème ?
- Feriez-vous confiance à ce score pour prendre une décision d'intervention ?
