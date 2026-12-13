from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models_db import RESULTATS_SUIVI_VALIDES, STATUTS_VALIDES, Intervention
from app.schemas import InterventionCreate, InterventionOut, InterventionUpdate

router = APIRouter(tags=["interventions"])


def _valider_statut(statut: str | None) -> None:
    if statut is not None and statut not in STATUTS_VALIDES:
        raise HTTPException(400, f"statut invalide, attendu l'un de {STATUTS_VALIDES}")


def _valider_resultat_suivi(resultat: str | None) -> None:
    if resultat is not None and resultat not in RESULTATS_SUIVI_VALIDES:
        raise HTTPException(
            400,
            f"resultat_suivi invalide, attendu l'un de {[r for r in RESULTATS_SUIVI_VALIDES if r is not None]}",
        )


@router.get("/interventions", response_model=list[InterventionOut])
def lister_interventions(
    id_etudiant: int | None = None, db: Session = Depends(get_db)
) -> list[InterventionOut]:
    requete = select(Intervention).order_by(Intervention.cree_le.desc())
    if id_etudiant is not None:
        requete = requete.where(Intervention.id_etudiant == id_etudiant)
    lignes = db.execute(requete).scalars().all()
    return [InterventionOut.model_validate(i) for i in lignes]


@router.get("/interventions/synthese")
def synthese_interventions(db: Session = Depends(get_db)) -> dict:
    """Vue de synthese du suivi : comptages par statut et par resultat_suivi."""
    total = db.execute(select(func.count()).select_from(Intervention)).scalar() or 0
    par_statut = {
        row[0]: row[1]
        for row in db.execute(
            select(Intervention.statut, func.count()).group_by(Intervention.statut)
        ).fetchall()
    }
    par_resultat = {
        (row[0] or "non_renseigne"): row[1]
        for row in db.execute(
            select(Intervention.resultat_suivi, func.count()).group_by(Intervention.resultat_suivi)
        ).fetchall()
    }
    return {"total": total, "par_statut": par_statut, "par_resultat_suivi": par_resultat}


@router.post("/interventions", response_model=InterventionOut, status_code=201)
def creer_intervention(
    payload: InterventionCreate, db: Session = Depends(get_db)
) -> InterventionOut:
    _valider_statut(payload.statut)
    _valider_resultat_suivi(payload.resultat_suivi)
    intervention = Intervention(**payload.model_dump())
    db.add(intervention)
    db.commit()
    db.refresh(intervention)
    return InterventionOut.model_validate(intervention)


@router.put("/interventions/{intervention_id}", response_model=InterventionOut)
def maj_intervention(
    intervention_id: int, payload: InterventionUpdate, db: Session = Depends(get_db)
) -> InterventionOut:
    _valider_statut(payload.statut)
    _valider_resultat_suivi(payload.resultat_suivi)
    intervention = db.get(Intervention, intervention_id)
    if intervention is None:
        raise HTTPException(404, "Intervention introuvable")
    for champ, valeur in payload.model_dump(exclude_unset=True).items():
        setattr(intervention, champ, valeur)
    db.commit()
    db.refresh(intervention)
    return InterventionOut.model_validate(intervention)


@router.delete("/interventions/{intervention_id}", status_code=204, response_model=None)
def supprimer_intervention(intervention_id: int, db: Session = Depends(get_db)) -> None:
    intervention = db.get(Intervention, intervention_id)
    if intervention is None:
        raise HTTPException(404, "Intervention introuvable")
    db.delete(intervention)
    db.commit()
