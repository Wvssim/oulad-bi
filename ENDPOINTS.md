# Endpoints API — OULAD BI v2

Base URL : `http://localhost:8000`

---

## File d'action hebdomadaire

### `GET /file-action`

Retourne la liste des étudiants à risque sans intervention active, triés par score décroissant, limités à la capacité de suivi. Croise les scores ML avec la base d'interventions SQLite.

**Paramètres query :**

| Paramètre | Type | Défaut | Description |
|-----------|------|--------|-------------|
| `seuil` | float | 0.7 | Score de risque minimum (0.0 – 1.0) |
| `capacite` | int | 50 | Nombre max d'étudiants dans les priorités (1 – 500) |

**Réponse 200 :**
```json
{
  "seuil": 0.7,
  "capacite": 50,
  "kpis": {
    "n_a_risque": 142,
    "n_sans_suivi": 98,
    "n_avec_suivi": 44,
    "couverture_pct": 31.0
  },
  "priorites": [
    {
      "id_etudiant": 11391,
      "id_module_presentation": 1,
      "code_module": "BBB",
      "code_presentation": "2013J",
      "risk_score": 0.9312,
      "raisons": [
        "Aucune evaluation soumise en semaines 1-4",
        "Aucune connexion VLE en 4 semaines"
      ],
      "suivi_actif": false
    }
  ],
  "deja_suivis": [ ... ]
}
```

---

### `GET /file-action/export.csv`

Exporte les priorités (étudiants sans suivi actif) au format CSV.

**Paramètres query :** idem `/file-action`

**Réponse 200 :** `text/csv`, en-têtes : `id_etudiant`, `id_module_presentation`, `code_module`, `code_presentation`, `risk_score`, `raison_1`, `raison_2`, `raison_3`.

---

## Étudiants

### `GET /etudiants`

Liste paginée des inscriptions avec filtres et tri.

**Paramètres query :**

| Paramètre | Type | Défaut | Description |
|-----------|------|--------|-------------|
| `page` | int | 1 | Numéro de page |
| `taille_page` | int | 50 | Résultats par page |
| `code_module` | str | — | Filtre par module (ex: `AAA`) |
| `annee` | int | — | Filtre par année (2013 ou 2014) |
| `resultat_final` | str | — | `Pass`, `Fail`, `Withdrawn`, `Distinction` |
| `risque_min` | float | — | Score de risque minimum (0.0 – 1.0) |
| `tri` | str | — | Colonne de tri, `-` préfixe = descendant (ex: `-risque`) |

**Réponse 200 :**
```json
{
  "total": 32593,
  "page": 1,
  "taille_page": 50,
  "items": [
    {
      "id_etudiant": 11391,
      "id_module_presentation": 1,
      "code_module": "AAA",
      "code_presentation": "2013B",
      "annee": 2013,
      "genre": "M",
      "resultat_final": "Pass",
      "risk_score": 0.23,
      "credits_etudies": 60
    }
  ]
}
```

---

### `GET /etudiants/{id_etudiant}/{id_module_presentation}`

Fiche complète d'une inscription avec engagement hebdomadaire et score de risque.

**Réponse 200 :**
```json
{
  "inscription": { ... },
  "engagement_semaines": [
    { "semaine": 1, "total_clics": 42, "nb_ressources": 5 }
  ],
  "risk_score": 0.78
}
```

---

## Prédiction

### `POST /predict`

Calcule le score de risque pour une inscription et retourne les raisons SHAP.

**Corps :**
```json
{
  "id_etudiant": 11391,
  "id_module_presentation": 1
}
```

**Réponse 200 :**
```json
{
  "id_etudiant": 11391,
  "id_module_presentation": 1,
  "risk_score": 0.78,
  "raisons": [
    "Score moyen aux évaluations = 32.0/100",
    "Semaines avec activité VLE (sem. 1-4) = 1 semaine(s)",
    "Crédits inscrits : 60"
  ],
  "version_modele": "2.0.0",
  "fenetre": "semaines 1-4"
}
```

---

## Interventions

### `GET /interventions`

Liste toutes les interventions.

**Réponse 200 :**
```json
[
  {
    "id": 1,
    "id_etudiant": 11391,
    "id_module_presentation": 1,
    "type_intervention": "Appel téléphonique",
    "note": "Premier contact",
    "statut": "Ouverte",
    "resultat_suivi": null,
    "date_creation": "2026-12-12T10:00:00"
  }
]
```

---

### `POST /interventions`

Crée une nouvelle intervention.

**Corps :**
```json
{
  "id_etudiant": 11391,
  "id_module_presentation": 1,
  "type_intervention": "Appel téléphonique",
  "note": "Premier contact",
  "statut": "Ouverte"
}
```

**Réponse 201 :** l'intervention créée (même schéma que GET).

---

### `PATCH /interventions/{id}`

Met à jour le statut et/ou le résultat de suivi d'une intervention.

**Corps (tous optionnels) :**
```json
{
  "statut": "Fermée",
  "resultat_suivi": "joint"
}
```

**Valeurs `resultat_suivi` acceptées :** `joint`, `non_joint`, `amélioration_constatée`, `sans_suite`

**Réponse 200 :** l'intervention mise à jour.

---

### `GET /interventions/synthese`

Totaux par statut et résultat de suivi pour le panneau de synthèse.

**Réponse 200 :**
```json
{
  "total": 15,
  "par_statut": {
    "Ouverte": 8,
    "Fermée": 7
  },
  "par_resultat_suivi": {
    "joint": 5,
    "non_joint": 2,
    "amélioration_constatée": 3,
    "sans_suite": 1,
    "non_renseigne": 4
  }
}
```

---

## Modèle

### `GET /modele/metriques`

Retourne les métriques complètes du modèle depuis `metrics.json`.

**Réponse 200 (disponible) :**
```json
{
  "disponible": true,
  "version": "2.0.0",
  "date_entrainement": "2026-12-12",
  "modele_retenu": "Gradient Boosting",
  "fenetre_features": "semaines 1-4",
  "cible": "Withdrawn ou Fail (abandon/échec)",
  "n_inscriptions_total": 32593,
  "audit_fuite": "Aucune fuite temporelle détectée...",
  "split_aleatoire": { ... },
  "split_temporel": { ... },
  "fenetres_alerte": [ ... ],
  "equite": { ... },
  "explicabilite": { ... }
}
```

**Réponse 200 (indisponible) :**
```json
{
  "disponible": false,
  "message": "metrics.json introuvable."
}
```

---

## Health

### `GET /`

Vérifie que le backend est opérationnel.

**Réponse 200 :**
```json
{ "status": "ok" }
```
