"""Ingenierie des features partagee entre l'entrainement et le service /predict.

Garantit que le modele voit exactement les memes colonnes en entrainement
et en service (meme fonction des deux cotes).
"""

from __future__ import annotations

import pandas as pd

COLONNES_CATEGORIELLES = ["region", "highest_education", "imd_band", "age_band", "genre"]
COLONNES_NUMERIQUES = [
    "nb_tentatives_precedentes",
    "credits_etudies",
    "total_clics_total",
    "nb_semaines_actives",
    "nb_soumissions",
    "score_moyen",
    "taux_retard",
]
COLONNES_BOOLEENNES = ["aucune_soumission", "aucun_engagement"]


def construire_features_brutes(inscriptions: pd.DataFrame) -> pd.DataFrame:
    """A partir du tableau d'inscriptions fusionne (fact_resultat + agregats
    eval/engagement + dim_etudiant), produit les colonnes brutes du modele.
    Les "trous" (aucune soumission, aucun evenement VLE) sont rendus
    explicites par un indicateur plutot que masques par un remplissage
    silencieux, pour que le modele distingue "inactif" de "actif mais bon".
    """
    df = inscriptions.copy()
    df["aucune_soumission"] = df["score_moyen"].isna()
    df["aucun_engagement"] = df["total_clics_total"].isna()

    for col in ("total_clics_total", "nb_semaines_actives", "nb_soumissions", "score_moyen", "taux_retard"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    colonnes = COLONNES_CATEGORIELLES + COLONNES_NUMERIQUES + COLONNES_BOOLEENNES
    return df[colonnes]


def encoder_one_hot(df_brut: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df_brut, columns=COLONNES_CATEGORIELLES, dummy_na=True)


def construire_matrice_entrainement(inscriptions: pd.DataFrame) -> pd.DataFrame:
    """Utilise a l'entrainement : fixe l'ensemble des colonnes encodees."""
    return encoder_one_hot(construire_features_brutes(inscriptions))


def construire_matrice_features(
    inscriptions: pd.DataFrame, feature_columns: list[str]
) -> pd.DataFrame:
    """Utilise au service : encode puis realigne sur les colonnes d'entrainement."""
    encoded = encoder_one_hot(construire_features_brutes(inscriptions))
    return encoded.reindex(columns=feature_columns, fill_value=0)
