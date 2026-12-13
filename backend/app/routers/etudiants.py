from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_loader import DataStore, get_store
from app.db import get_db
from app.models_db import Intervention
from app.schemas import (
    EngagementSemaineOut,
    EtudiantDetailOut,
    EtudiantListeOut,
    InscriptionOut,
    InterventionOut,
)
from app.utils import df_vers_dicts

router = APIRouter(tags=["etudiants"])

TRIS_VALIDES = {"risque", "-risque"}


@router.get("/etudiants", response_model=EtudiantListeOut)
def lister_etudiants(
    page: int = 1,
    taille_page: int = 25,
    code_module: str | None = None,
    resultat_final: str | None = None,
    risque_min: float | None = None,
    tri: str | None = None,
    store: DataStore = Depends(get_store),
) -> EtudiantListeOut:
    if page < 1:
        raise HTTPException(400, "page doit etre >= 1")
    if not (1 <= taille_page <= 200):
        raise HTTPException(400, "taille_page doit etre entre 1 et 200")

    df = store.inscriptions
    if code_module:
        df = df[df["code_module"] == code_module]
    if resultat_final:
        df = df[df["resultat_final"] == resultat_final]
    if risque_min is not None:
        df = df[df["risk_score"] >= risque_min]

    if tri == "risque":
        df = df.sort_values("risk_score", ascending=True)
    elif tri == "-risque":
        df = df.sort_values("risk_score", ascending=False)
    else:
        df = df.sort_values("id_resultat")

    total = len(df)
    debut = (page - 1) * taille_page
    page_df = df.iloc[debut : debut + taille_page]

    colonnes = [
        "id_resultat",
        "id_etudiant",
        "id_module_presentation",
        "code_module",
        "code_presentation",
        "annee",
        "genre",
        "resultat_final",
        "nb_tentatives_precedentes",
        "credits_etudies",
        "risk_score",
    ]
    items = [InscriptionOut(**row) for row in df_vers_dicts(page_df[colonnes])]
    return EtudiantListeOut(items=items, total=total, page=page, taille_page=taille_page)


@router.get("/etudiants/{id_etudiant}", response_model=EtudiantDetailOut)
def obtenir_etudiant(
    id_etudiant: int,
    store: DataStore = Depends(get_store),
    db: Session = Depends(get_db),
) -> EtudiantDetailOut:
    profil = store.dim_etudiant[store.dim_etudiant["id_etudiant"] == id_etudiant]
    if profil.empty:
        raise HTTPException(404, "Etudiant introuvable")
    profil = profil.iloc[0]

    colonnes = [
        "id_resultat",
        "id_etudiant",
        "id_module_presentation",
        "code_module",
        "code_presentation",
        "annee",
        "genre",
        "resultat_final",
        "nb_tentatives_precedentes",
        "credits_etudies",
        "risk_score",
    ]
    inscriptions_df = store.inscriptions[store.inscriptions["id_etudiant"] == id_etudiant][colonnes]
    inscriptions = [InscriptionOut(**row) for row in df_vers_dicts(inscriptions_df)]

    engagement_df = (
        store.agg_engagement_semaine[store.agg_engagement_semaine["id_etudiant"] == id_etudiant]
        .groupby("semaine")
        .agg(total_clics=("total_clics", "sum"), nb_evenements=("nb_evenements", "sum"))
        .reset_index()
        .sort_values("semaine")
    )
    engagement = [EngagementSemaineOut(**row) for row in df_vers_dicts(engagement_df)]

    interventions_db = (
        db.execute(
            select(Intervention)
            .where(Intervention.id_etudiant == id_etudiant)
            .order_by(Intervention.cree_le.desc())
        )
        .scalars()
        .all()
    )
    interventions = [InterventionOut.model_validate(i) for i in interventions_db]

    return EtudiantDetailOut(
        id_etudiant=int(profil["id_etudiant"]),
        genre=profil["genre"],
        situation_handicap=profil["situation_handicap"],
        inscriptions=inscriptions,
        engagement=engagement,
        interventions=interventions,
    )
