# Configuration GitHub du dépôt OULAD BI

## Description du dépôt

```
Tableau de bord de suivi académique et prédiction d'abandon — DWH PostgreSQL, ETL Python, Power BI, FastAPI, React 19. OULAD dataset (32 593 inscriptions). AUC 0.8254, Lift top-10% 3.0×.
```

## Topics (mots-clés)

Ajouter les topics suivants dans **Settings → General → Topics** :

```
machine-learning
data-warehouse
fastapi
react
python
scikit-learn
etl
power-bi
educational-analytics
learning-analytics
dbt
airflow
```

## Épinglage (pin)

Dans le profil GitHub, épingler ce dépôt avec :
- Description : *Tableau de bord de suivi académique et prédiction d'abandon — OULAD*
- Badge CI dans le README (déjà présent)

## Paramètres recommandés

Dans **Settings → General** :
- ✅ Discussions : désactivées (projet académique)
- ✅ Issues : activées (pour le jury)
- ✅ Wiki : désactivé (documentation dans `/docs`)
- ✅ Packages : désactivés

Dans **Settings → Branches** :
- Branche par défaut : `master`
- Protection de branche (optionnel) : exiger que CI passe avant merge

## About (côté droit du dépôt)

- **Website** : lien vers démo Render/Vercel une fois déployé
- **Topics** : voir ci-dessus
- **Description** : voir ci-dessus

## Fichiers importants à s'assurer présents dans le dépôt

| Fichier | Rôle |
|---|---|
| `README.md` | Vue d'ensemble + captures + Mermaid |
| `MODEL_CARD.md` | Fiche ML transparente |
| `ARCHITECTURE.md` | Architecture application |
| `ENDPOINTS.md` | Référence API |
| `.github/workflows/ci.yml` | Badge CI vert |
| `captures/*.jpg` | 7 captures thème sombre |
| `docs/SCRIPT_DEMO_2MIN.md` | Script démo |
