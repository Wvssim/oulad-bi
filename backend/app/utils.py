"""Utilitaires partages entre routeurs."""

from __future__ import annotations

import pandas as pd


def df_vers_dicts(df: pd.DataFrame) -> list[dict]:
    """Convertit un DataFrame en liste de dicts avec NaN -> None (Pydantic
    accepte None pour un champ optionnel, pas NaN)."""
    propre = df.astype(object).where(pd.notnull(df), None)
    return propre.to_dict(orient="records")
