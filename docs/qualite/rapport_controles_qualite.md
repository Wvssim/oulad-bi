# Rapport des controles qualite (C1-C8)

**8/8 controles passes.**

| Code | Controle | Statut | Detail |
|---|---|---|---|
| C1 | Volumetrie CSV -> stg | ✅ OK | toutes les tables correspondent |
| C2 | Unicite des cles dimensionnelles | ✅ OK | aucune cle dupliquee |
| C3 | Integrite referentielle faits -> dimensions | ✅ OK | aucune ligne orpheline |
| C4 | Plages de valeurs valides | ✅ OK | toutes les valeurs dans les plages attendues |
| C5 | Valeurs critiques non nulles | ✅ OK | aucune valeur critique manquante |
| C6 | Coherence des ponderations (TMA+CMA = 100) | ✅ OK | 100 partout (hors anomalie documentee GGG, evaluations continues a poids 0) |
| C7 | Coherence jour_inscription <= jour_desinscription | ✅ OK | coherent |
| C8 | Coherence des totaux (fait <-> agregat) | ✅ OK | fact_resultat=32593 (stg=32593), clics fact=39605099 = clics agg=39605099 |