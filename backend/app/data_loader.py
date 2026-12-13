"""Chargement en memoire des instantanes CSV du DWH (lecture seule).

Les CSV sont produits par scripts/export_dwh_snapshot.py a partir du vrai
entrepot PostgreSQL. Charges une fois au demarrage de l'API, jamais
reecrits par l'application.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from app.config import DATA_DIR
from app.features_inscriptions import construire_inscriptions_brutes
from app.risk import calculer_risques


@dataclass
class DataStore:
    dim_etudiant: pd.DataFrame
    dim_module: pd.DataFrame
    fact_resultat: pd.DataFrame
    fact_evaluation: pd.DataFrame
    agg_engagement_semaine: pd.DataFrame
    inscriptions: pd.DataFrame = field(default_factory=pd.DataFrame)
    risk_source: str = "heuristique"


_store: DataStore | None = None


def _construire_inscriptions(store: DataStore) -> tuple[pd.DataFrame, str]:
    inscriptions = construire_inscriptions_brutes(
        store.dim_etudiant,
        store.dim_module,
        store.fact_resultat,
        store.fact_evaluation,
        store.agg_engagement_semaine,
    )
    risque, source = calculer_risques(inscriptions)
    inscriptions["risk_score"] = risque
    return inscriptions, source


def charger_donnees() -> DataStore:
    global _store
    store = DataStore(
        dim_etudiant=pd.read_csv(DATA_DIR / "dim_etudiant.csv"),
        dim_module=pd.read_csv(DATA_DIR / "dim_module.csv"),
        fact_resultat=pd.read_csv(DATA_DIR / "fact_resultat.csv"),
        fact_evaluation=pd.read_csv(DATA_DIR / "fact_evaluation.csv"),
        agg_engagement_semaine=pd.read_csv(DATA_DIR / "agg_engagement_semaine.csv"),
    )
    store.inscriptions, store.risk_source = _construire_inscriptions(store)
    _store = store
    return store


def get_store() -> DataStore:
    if _store is None:
        return charger_donnees()
    return _store
