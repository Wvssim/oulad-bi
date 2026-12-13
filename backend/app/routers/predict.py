from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.data_loader import DataStore, get_store
from app.risk import fenetre_modele, raisons_par_inscription, version_modele
from app.schemas import PredictRequest, PredictResponse

router = APIRouter(tags=["predict"])


@router.post("/predict", response_model=PredictResponse)
def predire(payload: PredictRequest, store: DataStore = Depends(get_store)) -> PredictResponse:
    df = store.inscriptions[
        (store.inscriptions["id_etudiant"] == payload.id_etudiant)
        & (store.inscriptions["id_module_presentation"] == payload.id_module_presentation)
    ]
    if df.empty:
        raise HTTPException(404, "Inscription introuvable (id_etudiant, id_module_presentation)")

    row = df.iloc[0]
    risk_score = float(row["risk_score"])
    raisons = raisons_par_inscription(row, n_top=3)

    return PredictResponse(
        id_etudiant=payload.id_etudiant,
        id_module_presentation=payload.id_module_presentation,
        risk_score=round(risk_score, 4),
        source=store.risk_source,
        raisons=raisons,
        version_modele=version_modele(),
        fenetre=fenetre_modele(),
    )
