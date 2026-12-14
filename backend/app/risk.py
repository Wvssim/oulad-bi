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
    """Retourne n_top raisons specifiques au profil de l'etudiant.

    Construit des raisons basees sur les valeurs reelles de l'inscription,
    sans dependre des importances SHAP globales du bundle (qui sont les memes
    pour tous les etudiants a haut risque et donc non discriminantes).
    """
    r = inscription_row

    def _nan(v: object) -> bool:
        try:
            return v is None or (isinstance(v, float) and np.isnan(v))
        except TypeError:
            return False

    score = r.get("score_moyen", None)
    nb_soum = r.get("nb_soumissions", None)
    total_clics = r.get("total_clics_total", None)
    nb_sem = r.get("nb_semaines_actives", None)
    taux_ret = r.get("taux_retard", None)
    tentatives = r.get("nb_tentatives_precedentes", None)
    credits = r.get("credits_etudies", None)

    score_v = None if _nan(score) else float(score)
    nb_soum_v = 0 if _nan(nb_soum) else int(nb_soum)
    clics_v = None if _nan(total_clics) else int(total_clics)
    sem_v = None if _nan(nb_sem) else int(nb_sem)
    ret_v = None if _nan(taux_ret) else float(taux_ret)
    tent_v = 0 if _nan(tentatives) else int(tentatives)
    cred_v = None if _nan(credits) else int(credits)

    raisons: list[str] = []

    # Signal 1 : évaluations
    if nb_soum_v == 0 or score_v is None:
        raisons.append("Aucune évaluation soumise en semaines 1-4")
    elif score_v == 0:
        raisons.append(f"Score de 0/100 sur {nb_soum_v} évaluation(s) soumise(s)")
    elif score_v < 40:
        raisons.append(f"Score moyen de {score_v:.0f}/100 aux évaluations (sem. 1-4)")
    elif score_v < 60:
        raisons.append(f"Score de {score_v:.0f}/100 — risque d'échec")

    # Signal 2 : engagement plateforme
    if clics_v is None or (sem_v is not None and sem_v == 0):
        raisons.append("Aucune connexion à la plateforme en 4 semaines")
    elif sem_v == 1 and clics_v is not None:
        raisons.append(f"Connexion à la plateforme 1 seule semaine sur 4 ({clics_v} visite(s))")
    elif clics_v is not None and clics_v < 20:
        raisons.append(f"Très peu d'activité sur la plateforme : {clics_v} visite(s) en 4 semaines")
    elif clics_v is not None and clics_v < 60 and sem_v is not None and sem_v <= 2:
        raisons.append(f"Activité faible sur la plateforme : {clics_v} visite(s) en {sem_v} semaine(s)")

    # Signal 3 : retard
    if len(raisons) < n_top and ret_v is not None and ret_v >= 0.75:
        raisons.append(f"{int(ret_v * 100)} % des devoirs remis en retard")
    elif len(raisons) < n_top and ret_v is not None and ret_v >= 0.5:
        raisons.append(f"Plus de la moitié des devoirs en retard ({int(ret_v * 100)} %)")

    # Signal 4 : tentatives antérieures
    if len(raisons) < n_top and tent_v >= 2:
        raisons.append(f"{tent_v} tentative(s) antérieure(s) sur ce module")
    elif len(raisons) < n_top and tent_v == 1:
        raisons.append("1 tentative antérieure sur ce module (échec ou abandon)")

    return (raisons or ["Profil à risque selon les signaux précoces disponibles"])[:n_top]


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
