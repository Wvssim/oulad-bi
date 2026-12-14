"""Endpoint /file-action — file d'action hebdomadaire.

Croise les scores de risque ML avec les interventions actives pour produire
la liste des etudiants a contacter en priorite cette semaine.
"""
from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_loader import DataStore, get_store
from app.db import get_db
from app.models_db import Intervention
from app.risk import raisons_par_inscription

router = APIRouter(tags=["file-action"])

_SEUIL_MIN = 0.0
_SEUIL_MAX = 1.0
_CAPACITE_MIN = 1
_CAPACITE_MAX = 500


def _construire_file(
    seuil: float,
    capacite: int,
    store: DataStore,
    db: Session,
) -> dict:
    """Logique metier partagee entre GET /file-action et GET /file-action/export.csv."""
    seuil = max(_SEUIL_MIN, min(_SEUIL_MAX, seuil))
    capacite = max(_CAPACITE_MIN, min(_CAPACITE_MAX, capacite))

    # Inscriptions au-dessus du seuil, triees par risque decroissant
    df = store.inscriptions
    a_risque = df[df["risk_score"] >= seuil].sort_values("risk_score", ascending=False)

    # IDs etudiants avec intervention active (ouverte ou en_cours)
    interventions_actives = set(
        db.execute(
            select(Intervention.id_etudiant).where(
                Intervention.statut.in_(["ouverte", "en_cours"])
            )
        ).scalars().all()
    )

    sans_suivi = []
    avec_suivi = []

    for _, row in a_risque.iterrows():
        id_e = int(row["id_etudiant"])
        suivi = id_e in interventions_actives
        entry = {
            "id_etudiant": id_e,
            "id_module_presentation": int(row["id_module_presentation"]),
            "code_module": str(row["code_module"]),
            "code_presentation": str(row["code_presentation"]),
            "risk_score": round(float(row["risk_score"]), 4),
            "raisons": raisons_par_inscription(row, n_top=3),
            "suivi_actif": suivi,
        }
        if suivi:
            avec_suivi.append(entry)
        else:
            sans_suivi.append(entry)

    n_sans = len(sans_suivi)
    n_avec = len(avec_suivi)
    n_total = n_sans + n_avec
    couverture = round(n_avec / n_total * 100, 1) if n_total > 0 else 0.0

    return {
        "seuil": seuil,
        "capacite": capacite,
        "kpis": {
            "n_a_risque": n_total,
            "n_sans_suivi": n_sans,
            "n_avec_suivi": n_avec,
            "couverture_pct": couverture,
        },
        "priorites": sans_suivi[:capacite],
        "deja_suivis": avec_suivi,
    }


@router.get("/file-action")
def file_action(
    seuil: float = 0.7,
    capacite: int = 50,
    store: DataStore = Depends(get_store),
    db: Session = Depends(get_db),
) -> dict:
    """File d'action hebdomadaire.

    Retourne les etudiants a risque >= seuil sans intervention active,
    limites a `capacite`, plus les KPIs de couverture.
    """
    return _construire_file(seuil, capacite, store, db)


@router.get("/file-action/export.csv")
def export_file_action_csv(
    seuil: float = 0.7,
    capacite: int = 50,
    store: DataStore = Depends(get_store),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Export CSV de la file d'action (uniquement les etudiants sans suivi actif)."""
    data = _construire_file(seuil, capacite, store, db)

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "id_etudiant",
            "id_module_presentation",
            "code_module",
            "code_presentation",
            "risk_score",
            "raison_1",
            "raison_2",
            "raison_3",
        ],
    )
    writer.writeheader()
    for item in data["priorites"]:
        raisons = item["raisons"] + ["", "", ""]
        writer.writerow(
            {
                "id_etudiant": item["id_etudiant"],
                "id_module_presentation": item["id_module_presentation"],
                "code_module": item["code_module"],
                "code_presentation": item["code_presentation"],
                "risk_score": item["risk_score"],
                "raison_1": raisons[0],
                "raison_2": raisons[1],
                "raison_3": raisons[2],
            }
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=file_action.csv"},
    )
