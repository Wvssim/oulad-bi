from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Depends

from app.data_loader import DataStore, get_store
from app.schemas import KPIResponse, ReussiteAbandonParModule

router = APIRouter(tags=["kpis"])

RESULTATS_REUSSITE = {"Pass", "Distinction"}


def _filtrer(
    df: pd.DataFrame, code_module: str | None, annee: int | None
) -> pd.DataFrame:
    if code_module:
        df = df[df["code_module"] == code_module]
    if annee is not None:
        df = df[df["annee"] == annee]
    return df


def _kpis_depuis(df: pd.DataFrame, nb_etudiants: int) -> KPIResponse:
    total = len(df)
    repartition = df["resultat_final"].value_counts().to_dict()
    nb_reussites = sum(repartition.get(r, 0) for r in RESULTATS_REUSSITE)
    nb_abandons = repartition.get("Withdrawn", 0)
    nb_echecs = repartition.get("Fail", 0)
    return KPIResponse(
        nb_etudiants=nb_etudiants,
        nb_inscriptions=total,
        taux_reussite=round(nb_reussites / total, 4) if total else 0.0,
        taux_abandon=round(nb_abandons / total, 4) if total else 0.0,
        taux_echec=round(nb_echecs / total, 4) if total else 0.0,
        repartition_resultats={k: int(v) for k, v in repartition.items()},
    )


@router.get("/kpis", response_model=KPIResponse)
def obtenir_kpis(
    code_module: str | None = None,
    annee: int | None = None,
    store: DataStore = Depends(get_store),
) -> KPIResponse:
    df = _filtrer(store.inscriptions, code_module, annee)
    nb_etudiants = df["id_etudiant"].nunique()
    return _kpis_depuis(df, nb_etudiants)


@router.get("/kpis/par-module", response_model=list[ReussiteAbandonParModule])
def kpis_par_module(
    annee: int | None = None, store: DataStore = Depends(get_store)
) -> list[ReussiteAbandonParModule]:
    df = _filtrer(store.inscriptions, None, annee)
    resultats = []
    for (id_mp, code_module, code_presentation, an), groupe in df.groupby(
        ["id_module_presentation", "code_module", "code_presentation", "annee"]
    ):
        total = len(groupe)
        repartition = groupe["resultat_final"].value_counts().to_dict()
        nb_reussites = sum(repartition.get(r, 0) for r in RESULTATS_REUSSITE)
        nb_abandons = repartition.get("Withdrawn", 0)
        nb_echecs = repartition.get("Fail", 0)
        resultats.append(
            ReussiteAbandonParModule(
                id_module_presentation=int(id_mp),
                code_module=code_module,
                code_presentation=code_presentation,
                annee=int(an),
                nb_inscriptions=total,
                taux_reussite=round(nb_reussites / total, 4) if total else 0.0,
                taux_abandon=round(nb_abandons / total, 4) if total else 0.0,
                taux_echec=round(nb_echecs / total, 4) if total else 0.0,
            )
        )
    resultats.sort(key=lambda r: (r.annee, r.code_presentation, r.code_module))
    return resultats
