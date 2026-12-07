# Prompt — mise en conformité visuelle stricte avec `apercu/index.html`

À coller tel quel dans la session Power BI (celle qui a l'accès GUI).

---

```
Contexte : D:\oulad-bi\powerbi\OuladBI.pbix a 4 pages construites
(Vue d'ensemble, Réussite et abandon, Engagement, Évaluations), connectées
à PostgreSQL. Un écart visuel persiste malgré deux tentatives : les
graphiques flottent toujours sur le fond gris sans contour (vérifié sur
la capture powerbi/captures/04_evaluations.jpg du 8 décembre), alors que
la référence (D:\oulad-bi\apercu\index.html, à ouvrir dans un navigateur
pour comparer en continu pendant tout le travail) encadre chaque
graphique dans une carte blanche nette.

IMPORTANT : le fichier powerbi/theme_oulad_complet.json (avec une section
"visualStyles": {"*": {"*": {...}}} censée forcer bordure/fond sur tous
les visuels via le thème) NE FONCTIONNE PAS — la derniere capture le
prouve, rien n'est visible malgre son application. Ne pas reessayer cette
approche ni en ecrire une variante : le format visualStyles est trop
fragile pour etre fiable ici. N'utiliser QUE powerbi/theme_oulad.json
(couleurs seules, celui-la marche d'apres la premiere capture) pour les
couleurs, et faire TOUT le reste (bordure, fond, rayon d'arrondi) a la
main, visuel par visuel, comme detaille dans la REGLE A ci-dessous. C'est
plus long mais c'est la seule methode qui a une chance de marcher.

Objectif : zéro écart visuel restant entre les 4 pages Power BI et
apercu/index.html, hors limites techniques de Power BI (ex. pas de donut
avec trou texte natif identique au pixel près — faire au plus proche).

RÈGLE A — à appliquer sur CHAQUE visuel graphique (hors cartes KPI),
sur les 4 pages, sans exception :
  1. Volet Format du visuel → Effets → Bordure du visuel : Activé,
     couleur #E4E6EB, épaisseur 1px.
  2. Effets → Arrière-plan : Activé, couleur #FFFFFF, transparence 0%.
  3. Effets → Ombre : désactivée (le HTML n'a pas d'ombre portée).
  4. Si l'option existe (Power BI récent) : Effets → Bordure → Rayon
     d'arrondi ≈ 12-14px.
  5. Général → Titre : activé, texte en gras, couleur #16181D, taille
     ~11-12pt (pas la taille par défaut, plus grande).
  6. Si le visuel a un sous-titre disponible : couleur #6B7280, taille
     ~9pt (sinon laisser le titre seul).
  7. Étiquettes de données (quand le visuel est un histogramme/barres) :
     Activées, couleur #6B7280, taille ~9pt — le HTML affiche toujours
     la valeur au-dessus/à côté de chaque barre.
  8. Axes : couleur des lignes et du texte #6B7280 ou #C7CBD3, jamais
     noir pur.

  Après avoir réglé le TOUT PREMIER visuel, vérifier immédiatement sur le
  canevas que le rectangle blanc avec bordure apparaît réellement avant
  de continuer sur les visuels suivants. Si rien n'apparaît visuellement
  après avoir active bordure+arriere-plan dans le panneau Format, ne pas
  continuer en pensant que ça a marché : chercher pourquoi (ex. version
  de Power BI qui renomme l'option, visuel du mauvais type, changement
  non enregistré) avant de répéter l'opération sur les 10+ autres
  visuels.

RÈGLE B — cartes KPI (vérifier qu'elles respectent bien ceci, certaines
sont déjà correctes d'après la capture reçue, confirmer les 5) :
  1. Effets → Arrière-plan : Activé, couleur #0B0B0C.
  2. Étiquette de catégorie (le libellé du KPI) : couleur #9AA0AD.
  3. Valeur : couleur #FFFFFF, gras, taille visible (~28-32pt).
  4. Effets → Bordure du visuel : désactivée (pas de bordure sur les
     cartes KPI, contrairement aux graphiques).
  5. Rayon d'arrondi ≈ 12-14px si l'option existe.

RÈGLE C — contenu de chaque page : NE RIEN AJOUTER qui n'est pas dans
apercu/index.html. Si un visuel supplémentaire a été ajouté précédemment
(ex. un tableau détaillé sur la page Évaluations), le retirer, sauf si
on te dit explicitement de le garder. Contenu attendu, page par page
(se référer aussi à 03_guide_construction_dashboards.md pour le détail
champs/mesures, ceci est la liste de référence, rien de plus) :
  - Vue d'ensemble : 5 cartes KPI + 1 donut (résultats finaux).
  - Réussite et abandon : 1 histogramme empilé horizontal (par module)
    + 3 histogrammes empilés horizontaux (âge, genre, handicap).
  - Engagement : 1 graphique en aires (clics par jour) + 1 histogramme
    (clics moyens par résultat) + 1 courbe par semaine et par module.
  - Évaluations : 3 cartes KPI + 1 histogramme (distribution des scores
    par tranche). Rien d'autre.

RÈGLE D — disposition : réorganiser à la souris pour que les visuels
liés soient sur une même rangée horizontale (comme les captures de
apercu/index.html déjà prises dans powerbi/captures/), pas empilés
verticalement par défaut.

VÉRIFICATION FINALE (obligatoire avant de me répondre que c'est fait) :
  1. Ouvrir apercu/index.html dans un navigateur à côté de Power BI
     Desktop.
  2. Pour CHACUNE des 4 pages : comparer visuellement côte à côte,
     lister explicitement tout écart restant (couleur, bordure
     manquante, visuel en trop ou en moins, disposition).
  3. Enregistrer le .pbix, régénérer les 4 captures dans
     powerbi/captures/ (mêmes noms de fichiers qu'actuellement, pour
     écraser les anciennes).
  4. Me renvoyer : (a) la liste des écarts restants s'il y en a, en
     étant honnête plutôt que d'affirmer une conformité totale non
     vérifiée, (b) confirmation que le .pbix est enregistré et les
     captures régénérées.

Ne fais aucune autre modification (pas de nouvelles mesures, pas de
nouvelles pages, pas de changement au modèle de données).
```
