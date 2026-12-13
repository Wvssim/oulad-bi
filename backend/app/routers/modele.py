"""Endpoint de transparence du modele : lit metrics.json et expose les metriques reelles."""

from __future__ import annotations

import json

from fastapi import APIRouter

from app.config import MODEL_PATH

router = APIRouter(tags=["modele"])

METRICS_PATH = MODEL_PATH.parent / "metrics.json"


@router.get("/modele/metriques")
def metriques_modele() -> dict:
    """Retourne les metriques reelles du modele depuis metrics.json.
    Si le fichier est absent, retourne un objet indiquant l'indisponibilite.
    """
    if not METRICS_PATH.exists():
        return {
            "disponible": False,
            "message": "metrics.json absent. Lancez backend/ml/train_dropout_model_v2.py pour generer les metriques.",
        }
    try:
        data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        return {"disponible": True, **data}
    except Exception as e:
        return {"disponible": False, "message": f"Erreur de lecture : {e}"}
