# Aligner Power BI sur le style du dashboard HTML (`apercu/index.html`)

Objectif : que les 4 pages Power BI utilisent les **mêmes couleurs et le
même esprit visuel** que l'aperçu local — pas un simple thème par défaut.
À faire une fois les 4 pages construites (`03_guide_construction_dashboards.md`).

## 1. Appliquer le thème de couleurs (1 clic, corrige l'essentiel)

**Affichage → Thèmes → Parcourir les thèmes...** → sélectionner
`powerbi/theme_oulad.json`.

Ce thème reprend exactement la palette du HTML :
- Dégradé bleu ordinal (Mention → Réussite → Échec → Abandon) :
  `#1b4fb8` → `#2f6fed` → `#6a9bf5` → `#b7cdfb`
- Fond blanc, texte `#16181D`
- Rouge d'alerte `#DC3C3D` (cohérent avec la carte "Taux d'Abandon" déjà
  en rouge au-delà de 30 %)

**Vérifier après application** : les graphiques à 4 catégories
(résultat final) doivent afficher les couleurs dans l'ordre
Mention/Réussite/Échec/Abandon. Si l'ordre est inversé ou mélangé, dans
chaque visuel concerné : **Format → Couleurs des données** → réassigner
manuellement chaque catégorie à sa couleur (copier les 4 codes hex
ci-dessus dans l'ordre).

## 2. Cartes KPI noires (réglage manuel, par carte)

Le thème ne force pas le fond des cartes KPI (la visualisation "Carte" de
Power BI n'a pas toutes ces options par thème global). Pour chaque carte
KPI, dans le volet Format :

- **Effets → Arrière-plan** : activer, couleur `#0B0B0C`
- **Étiquette de catégorie** (le libellé, ex. "Score moyen") : couleur
  `#9AA0AD` (gris clair, comme le HTML)
- **Valeur** : couleur `#FFFFFF`, gras

## 3. Disposition en grille (remplacer l'empilement automatique)

Réorganiser les visuels de chaque page à la souris pour se rapprocher de
la grille du HTML plutôt que l'empilement vertical par défaut :

- **Page Vue d'ensemble** : les 5 cartes KPI en une seule rangée horizontale
  en haut, puis le donut et les autres graphiques en dessous, côte à côte.
- **Autres pages** : grouper les graphiques liés sur une même rangée
  (ex. les 3 histogrammes démographiques "Âge / Genre / Handicap" alignés
  horizontalement, comme dans `apercu/index.html`).

Cette étape est cosmétique (glisser-déposer), pas structurelle — à faire
en dernier, une fois le contenu et les couleurs validés.

## 4. Arrondi des coins (optionnel, Power BI récent uniquement)

Si la version de Power BI Desktop le permet (**Format → Effets → Bordure
→ Rayon d'arrondi**), mettre ~8px sur les cartes KPI et les visuels pour
se rapprocher des coins arrondis du HTML. Ignorer si l'option est absente
(versions plus anciennes).
