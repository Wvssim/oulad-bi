"""Construction des agregats precoces d'engagement/evaluation, partagee
entre le service (app.data_loader) et l'entrainement (ml.train_dropout_model).

Voir app.config.RISK_SEMAINE_MAX / RISK_JOUR_MAX pour la justification de
la fenetre "alerte precoce".
"""

from __future__ import annotations

import pandas as pd

from app.config import RISK_JOUR_MAX, RISK_SEMAINE_MAX


def agregats_precoces(
    fact_evaluation: pd.DataFrame, agg_engagement_semaine: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    eval_precoce = fact_evaluation[fact_evaluation["jour_soumission"] <= RISK_JOUR_MAX]
    eval_agg = (
        eval_precoce.groupby(["id_etudiant", "id_module_presentation"])
        .agg(nb_soumissions=("score", "size"), score_moyen=("score", "mean"), taux_retard=("en_retard", "mean"))
        .reset_index()
    )

    engagement_precoce = agg_engagement_semaine[agg_engagement_semaine["semaine"] <= RISK_SEMAINE_MAX]
    engagement_agg = (
        engagement_precoce.groupby(["id_etudiant", "id_module_presentation"])
        .agg(total_clics_total=("total_clics", "sum"), nb_semaines_actives=("semaine", "nunique"))
        .reset_index()
    )
    return eval_agg, engagement_agg


def construire_inscriptions_brutes(
    dim_etudiant: pd.DataFrame,
    dim_module: pd.DataFrame,
    fact_resultat: pd.DataFrame,
    fact_evaluation: pd.DataFrame,
    agg_engagement_semaine: pd.DataFrame,
) -> pd.DataFrame:
    """Fusionne fact_resultat avec les dimensions et les agregats precoces.
    Conserve resultat_final/a_abandonne/jour_desinscription (necessaires
    pour definir la cible a l'entrainement) : c'est au code appelant de ne
    pas les utiliser comme features du modele (voir app.ml_features)."""
    eval_agg, engagement_agg = agregats_precoces(fact_evaluation, agg_engagement_semaine)

    return (
        fact_resultat.merge(dim_etudiant, on="id_etudiant", how="left")
        .merge(
            dim_module[["id_module_presentation", "code_module", "code_presentation", "annee"]],
            on="id_module_presentation",
            how="left",
        )
        .merge(eval_agg, on=["id_etudiant", "id_module_presentation"], how="left")
        .merge(engagement_agg, on=["id_etudiant", "id_module_presentation"], how="left")
    )
