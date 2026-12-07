# Mesures DAX

À créer dans la table `Mesures` (voir `01_connexion_et_modele.md`). Copier-coller
le nom et la formule dans **Accueil → Nouvelle mesure**.

## Effectifs

```dax
Nb Inscriptions = COUNTROWS(fact_resultat)
```

```dax
Nb Etudiants Uniques = DISTINCTCOUNT(fact_resultat[id_etudiant])
```

## Réussite / abandon

```dax
Nb Reussites =
CALCULATE(
    [Nb Inscriptions],
    fact_resultat[resultat_final] IN { "Pass", "Distinction" }
)
```

```dax
Nb Abandons =
CALCULATE([Nb Inscriptions], fact_resultat[resultat_final] = "Withdrawn")
```

```dax
Nb Echecs =
CALCULATE([Nb Inscriptions], fact_resultat[resultat_final] = "Fail")
```

```dax
Taux de Reussite = DIVIDE([Nb Reussites], [Nb Inscriptions])
```

```dax
Taux d'Abandon = DIVIDE([Nb Abandons], [Nb Inscriptions])
```

## Évaluations

```dax
Score Moyen = AVERAGE(fact_evaluation[score])
```

```dax
Score Median = MEDIAN(fact_evaluation[score])
```

```dax
Nb Soumissions = COUNTROWS(fact_evaluation)
```

```dax
Nb Soumissions Tardives =
CALCULATE([Nb Soumissions], fact_evaluation[en_retard] = TRUE)
```

```dax
Taux de Retard = DIVIDE([Nb Soumissions Tardives], [Nb Soumissions])
```

## Engagement (VLE)

```dax
Total Clics = SUM(fact_engagement[clics])
```

```dax
Clics Moyens par Etudiant =
DIVIDE([Total Clics], DISTINCTCOUNT(fact_engagement[id_etudiant]))
```

```dax
-- Utilise l'agregat pre-calcule (etape 8) plutot que de re-scanner
-- fact_engagement (10,7 M lignes) : plus rapide pour un visuel filtre
-- par semaine.
Clics Moyens par Semaine (agrege) =
DIVIDE(
    SUM(agg_engagement_semaine[total_clics]),
    DISTINCTCOUNT(agg_engagement_semaine[id_etudiant])
)
```

## Mesure croisée (engagement selon le résultat)

Cette mesure relie `fact_engagement` à `fact_resultat` : comme il n'y a pas de
relation directe entre les deux tables de faits (seulement via les
dimensions partagées), on utilise `TREATAS` pour propager le filtre du
résultat final vers les étudiants engagés.

```dax
Clics Moyens selon Resultat =
VAR EtudiantsDuResultat = VALUES(fact_resultat[id_etudiant])
RETURN
CALCULATE(
    [Clics Moyens par Etudiant],
    TREATAS(EtudiantsDuResultat, fact_engagement[id_etudiant])
)
```

## Note sur `USERELATIONSHIP`

Si Power BI a désactivé automatiquement une relation (pointillés dans la vue
modèle, cf. `01_connexion_et_modele.md` §2), et qu'une mesure doit
explicitement l'emprunter, l'écrire ainsi :

```dax
-- Exemple : forcer le chemin fact_engagement -> dim_module si inactif
Total Clics (via dim_module) =
CALCULATE([Total Clics], USERELATIONSHIP(fact_engagement[id_module_presentation], dim_module[id_module_presentation]))
```
