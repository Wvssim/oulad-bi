# Connexion Power BI et modèle de données

## 1. Connexion à PostgreSQL

Power BI Desktop → **Obtenir les données** → **Base de données** → **PostgreSQL**.

| Champ | Valeur |
|---|---|
| Serveur | `localhost:5432` |
| Base de données | `oulad_dwh` |
| Mode | **Import** (pas DirectQuery — cf. README, contrainte de performance sur un poste à 16 Go) |
| Utilisateur / mot de passe | voir `.env` (`DB_USER` / `DB_PASSWORD`) |

Dans le navigateur de tables, importer uniquement le schéma **`dwh`** (pas `raw` ni `stg`, qui sont des zones techniques internes) :

- `dim_module`
- `dim_etudiant`
- `dim_evaluation`
- `dim_activite_vle`
- `dim_temps`
- `fact_resultat`
- `fact_evaluation`
- `fact_engagement`
- `agg_engagement_semaine`

Si PostgreSQL ne répond pas : le conteneur Docker tourne peut-être pas.
```powershell
docker start oulad-postgres
```

## 2. Relations à créer (vue Modèle)

Power BI détecte parfois les relations automatiquement via les noms de colonnes ; vérifier et corriger si besoin. Toutes les relations sont **un-à-plusieurs** (1 dimension → N faits), filtrage **à sens unique** (dimension → fait) sauf indication contraire.

| Table source (côté 1) | Colonne | Table cible (côté N) | Colonne |
|---|---|---|---|
| `dim_module` | `id_module_presentation` | `fact_resultat` | `id_module_presentation` |
| `dim_module` | `id_module_presentation` | `fact_evaluation` | `id_module_presentation` |
| `dim_module` | `id_module_presentation` | `fact_engagement` | `id_module_presentation` |
| `dim_module` | `id_module_presentation` | `agg_engagement_semaine` | `id_module_presentation` |
| `dim_etudiant` | `id_etudiant` | `fact_resultat` | `id_etudiant` |
| `dim_etudiant` | `id_etudiant` | `fact_evaluation` | `id_etudiant` |
| `dim_etudiant` | `id_etudiant` | `fact_engagement` | `id_etudiant` |
| `dim_etudiant` | `id_etudiant` | `agg_engagement_semaine` | `id_etudiant` |
| `dim_evaluation` | `id_evaluation` | `fact_evaluation` | `id_evaluation` |
| `dim_activite_vle` | `id_activite_vle` | `fact_engagement` | `id_activite_vle` |
| `dim_temps` | `id_jour` | `fact_engagement` | `id_jour` |

**Attention aux relations multiples vers `dim_etudiant` et `dim_module`** : Power BI n'autorise qu'un seul chemin de filtrage actif entre deux tables à la fois. Si plusieurs chemins existent déjà (ex. `fact_engagement` lié à `dim_module` à la fois directement et via `agg_engagement_semaine`), laisser Power BI désactiver automatiquement les chemins redondants (relations en pointillés) — c'est normal, pas une erreur. Utiliser `USERELATIONSHIP()` dans une mesure si besoin d'activer un chemin inactif.

## 3. Colonnes à catégoriser

- `dim_temps[jour]` → catégorie de données : **ne pas** marquer comme Date (ce sont des jours relatifs, pas des dates calendaires). Le laisser en nombre entier.
- `fact_resultat[resultat_final]`, `dim_etudiant[genre]`, etc. → texte, pas de tri particulier.
- Masquer les colonnes techniques inutiles en rapport (`id_resultat`, `id_fait_evaluation`, `id_fait_engagement`) : clic droit → **Masquer dans la vue de rapport** (elles restent utiles pour les relations, juste pas affichées aux utilisateurs).

## 4. Table de mesures dédiée

Créer une table vide "Mesures" (**Accueil → Entrer des données**, table vide nommée `Mesures`) pour y ranger toutes les mesures DAX du fichier `02_mesures_dax.md` plutôt que de les éparpiller dans les tables de faits. C'est la convention standard Power BI pour garder le modèle lisible.
