"""Score de risque d'abandon par inscription.

Deux sources :
1. Modele entraine (backend/ml/model.joblib) quand il est present.
2. Heuristique transparente sinon (jamais un chiffre invente).
"""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd

from app.config import MODEL_PATH

_modele_cache: object | None = None
_modele_charge = False


def _get_modele():
    global _modele_cache, _modele_charge
    if not _modele_charge:
        _modele_charge = True
        if MODEL_PATH.exists():
            try:
                _modele_cache = joblib.load(MODEL_PATH)
            except Exception:
                _modele_cache = None
    return _modele_cache


def risque_heuristique(inscriptions: pd.DataFrame) -> pd.Series:
    df = inscriptions
    rang_engagement = df.groupby("id_module_presentation")["total_clics_total"].rank(
        pct=True, na_option="bottom"
    )
    risk_engagement = 1.0 - rang_engagement.fillna(0.0)
    risk_engagement = np.where(df["total_clics_total"].isna(), 1.0, risk_engagement)

    taux_retard = pd.to_numeric(df["taux_retard"], errors="coerce").fillna(1.0)
    score_moyen = pd.to_numeric(df["score_moyen"], errors="coerce").fillna(0.0)
    risk_evaluation = np.where(
        df["score_moyen"].isna(),
        1.0,
        0.5 * taux_retard + 0.5 * (1.0 - score_moyen / 100.0),
    )

    risk_attempts = (df["nb_tentatives_precedentes"].clip(lower=0) / 3.0).clip(upper=1.0)
    score = 0.45 * risk_engagement + 0.40 * risk_evaluation + 0.15 * risk_attempts
    return pd.Series(np.clip(score, 0.0, 1.0), index=df.index)


def calculer_risques(inscriptions: pd.DataFrame) -> tuple[pd.Series, str]:
    bundle = _get_modele()
    if bundle is not None:
        try:
            from app.ml_features import construire_matrice_features
            X = construire_matrice_features(inscriptions, bundle["feature_columns"])
            proba = bundle["model"].predict_proba(X)[:, 1]
            return pd.Series(proba, index=inscriptions.index), "modele"
        except Exception:
            pass
    return risque_heuristique(inscriptions), "heuristique"


def raisons_par_inscription(
    inscription_row: pd.Series,
    n_top: int = 3,
) -> list[str]:
    """Retourne les n_top principales raisons du score pour une inscription.

    Utilise les raisons globales du bundle si disponibles, sinon construit
    des raisons heuristiques a partir des valeurs de l'inscription.
    """
    bundle = _get_modele()
    if bundle is not None and "top3_raisons_fr" in bundle:
        raisons = bundle.get("top3_raisons_fr", [])[:n_top]
        # Personnalise avec les valeurs reelles de l'inscription
        raisons_personnalisees = []
        for r in raisons:
            if "Score moyen" in r:
                val = inscription_row.get("score_moyen", None)
                if val is not None and val > 0:
                    raisons_personnalisees.append(f"Score moyen aux evaluations = {float(val):.1f}/100")
                else:
                    raisons_personnalisees.append("Aucun score d'evaluation disponible (semaines 1-4)")
            elif "clics" in r or "activite" in r:
                val = inscription_row.get("total_clics_total", None)
                if val is not None and val > 0:
                    raisons_personnalisees.append(f"Activite VLE faible : {int(val)} clic(s) en semaines 1-4")
                else:
                    raisons_personnalisees.append("Aucune activite VLE detectee en semaines 1-4")
            elif "Semaines" in r:
                val = inscription_row.get("nb_semaines_actives", None)
                if val is not None and val > 0:
                    raisons_personnalisees.append(f"Semaines actives VLE : {int(val)} sur 4")
                else:
                    raisons_personnalisees.append("Aucune semaine active sur la plateforme VLE")
            elif "credits" in r.lower() or "Credits" in r:
                val = inscription_row.get("credits_etudies", None)
                if val is not None:
                    raisons_personnalisees.append(f"Charge : {int(val)} credits inscrits")
                else:
                    raisons_personnalisees.append(r)
            else:
                raisons_personnalisees.append(r)
        return raisons_personnalisees[:n_top]

    # Heuristique : construire les raisons a partir des valeurs
    raisons = []
    score_m = inscription_row.get("score_moyen", None)
    clics = inscription_row.get("total_clics_total", None)
    semaines = inscription_row.get("nb_semaines_actives", None)
    taux_ret = inscription_row.get("taux_retard", None)
    tentatives = inscription_row.get("nb_tentatives_precedentes", 0)

    if clics is None or (isinstance(clics, float) and clics == 0):
        raisons.append("Aucune activite VLE detectee en semaines 1-4")
    elif clics is not None and clics < 50:
        raisons.append(f"Activite VLE faible ({int(clics)} clics en semaines 1-4)")

    if score_m is None or (isinstance(score_m, float) and score_m == 0):
        raisons.append("Aucun score d'evaluation disponible")
    elif score_m is not None and score_m < 50:
        raisons.append(f"Score moyen bas ({float(score_m):.1f}/100)")

    if taux_ret is not None and taux_ret > 0.5:
        raisons.append(f"Soumissions majoritairement en retard ({float(taux_ret)*100:.0f} %)")

    if tentatives is not None and tentatives > 0:
        raisons.append(f"{int(tentatives)} tentative(s) anterieure(s) echouee(s)")

    if semaines is not None and semaines == 0:
        raisons.append("Aucune semaine active sur la plateforme")

    return (raisons or ["Profil a risque selon les signaux precoces disponibles"])[:n_top]


def version_modele() -> str:
    bundle = _get_modele()
    if bundle is not None:
        return bundle.get("version", "v1")
    return "heuristique"


def fenetre_modele() -> str:
    bundle = _get_modele()
    if bundle is not None:
        sem = bundle.get("semaine_max", 4)
        jour = bundle.get("jour_max", 28)
        return f"semaine <= {sem}, jour_soumission <= {jour}"
    return "heuristique"
