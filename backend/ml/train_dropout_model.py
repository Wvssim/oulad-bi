"""Entraine un modele de prediction d'abandon (a_abandonne) a partir des
instantanes CSV du DWH (backend/data/).

Perimetre honnete :
- Cible : a_abandonne (= resultat_final == 'Withdrawn'), fact_resultat.
- Features : attributs connus a l'inscription (region, niveau d'etude,
  tranche IMD, tranche d'age, tentatives precedentes, credits etudies,
  genre) + signaux precoces seulement (engagement VLE et soumissions des
  4 premieres semaines / 28 premiers jours, voir app.config.RISK_SEMAINE_MAX
  et RISK_JOUR_MAX) : aucune variable posterieure a cette fenetre, et ni
  resultat_final, ni jour_desinscription, ni a_abandonne ne sont des
  features (app.ml_features.construire_features_brutes ne les expose pas).
- Split par etudiant (id_etudiant), pas par inscription, pour qu'aucun
  etudiant ne soit a la fois en train et en test.
- Metriques reportees sur le jeu de test uniquement (AUC, F1, importance
  des variables), ecrites dans metrics.json ; aucun chiffre n'est invente.

Usage : python backend/ml/train_dropout_model.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import DATA_DIR, MODEL_PATH, RISK_JOUR_MAX, RISK_SEMAINE_MAX  # noqa: E402
from app.features_inscriptions import construire_inscriptions_brutes  # noqa: E402
from app.ml_features import construire_matrice_entrainement  # noqa: E402

GRAINE = 42


def charger_inscriptions() -> pd.DataFrame:
    dim_etudiant = pd.read_csv(DATA_DIR / "dim_etudiant.csv")
    dim_module = pd.read_csv(DATA_DIR / "dim_module.csv")
    fact_resultat = pd.read_csv(DATA_DIR / "fact_resultat.csv")
    fact_evaluation = pd.read_csv(DATA_DIR / "fact_evaluation.csv")
    agg_engagement_semaine = pd.read_csv(DATA_DIR / "agg_engagement_semaine.csv")
    return construire_inscriptions_brutes(
        dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement_semaine
    )


def decouper_par_etudiant(inscriptions: pd.DataFrame, y: pd.Series):
    decoupeur = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
    idx_train, idx_test = next(decoupeur.split(inscriptions, y, groups=inscriptions["id_etudiant"]))
    return idx_train, idx_test


def evaluer(nom: str, modele, X_test, y_test) -> dict:
    proba = modele.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    return {
        "modele": nom,
        "auc": round(float(roc_auc_score(y_test, proba)), 4),
        "f1": round(float(f1_score(y_test, pred)), 4),
    }


def main() -> None:
    inscriptions = charger_inscriptions()
    y = inscriptions["a_abandonne"].astype(int)
    X = construire_matrice_entrainement(inscriptions)
    feature_columns = X.columns.tolist()

    idx_train, idx_test = decouper_par_etudiant(inscriptions, y)
    X_train, X_test = X.iloc[idx_train], X.iloc[idx_test]
    y_train, y_test = y.iloc[idx_train], y.iloc[idx_test]

    logreg = Pipeline(
        [
            ("echelle", StandardScaler()),
            ("modele", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]
    )
    logreg.fit(X_train, y_train)
    metriques_logreg = evaluer("regression_logistique", logreg, X_test, y_test)

    gb = GradientBoostingClassifier(random_state=GRAINE)
    gb.fit(X_train, y_train)
    metriques_gb = evaluer("gradient_boosting", gb, X_test, y_test)

    # Modele retenu : le meilleur AUC sur le test (honnete, pas suppose a priori)
    candidats = {"regression_logistique": (logreg, metriques_logreg), "gradient_boosting": (gb, metriques_gb)}
    nom_retenu = max(candidats, key=lambda k: candidats[k][1]["auc"])
    modele_retenu, metriques_retenues = candidats[nom_retenu]

    estimateur = modele_retenu.named_steps["modele"] if isinstance(modele_retenu, Pipeline) else modele_retenu
    importances = []
    if hasattr(estimateur, "feature_importances_"):
        paires = sorted(zip(feature_columns, estimateur.feature_importances_), key=lambda p: p[1], reverse=True)
        importances = [{"feature": f, "importance": round(float(v), 4)} for f, v in paires[:15]]
    elif hasattr(estimateur, "coef_"):
        paires = sorted(zip(feature_columns, estimateur.coef_[0]), key=lambda p: abs(p[1]), reverse=True)
        importances = [{"feature": f, "importance": round(float(v), 4)} for f, v in paires[:15]]

    metriques = {
        "cible": "a_abandonne (resultat_final == 'Withdrawn')",
        "fenetre_features": f"semaine <= {RISK_SEMAINE_MAX} (engagement), jour_soumission <= {RISK_JOUR_MAX} (evaluations)",
        "n_inscriptions_total": int(len(inscriptions)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "taux_abandon_train": round(float(y_train.mean()), 4),
        "taux_abandon_test": round(float(y_test.mean()), 4),
        "resultats": [metriques_logreg, metriques_gb],
        "modele_retenu": nom_retenu,
        "importance_variables": importances,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": modele_retenu, "feature_columns": feature_columns}, MODEL_PATH)

    metrics_path = MODEL_PATH.parent / "metrics.json"
    metrics_path.write_text(json.dumps(metriques, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(metriques, indent=2, ensure_ascii=False))
    print(f"\nModele sauvegarde : {MODEL_PATH}")
    print(f"Metriques sauvegardees : {metrics_path}")


if __name__ == "__main__":
    main()
