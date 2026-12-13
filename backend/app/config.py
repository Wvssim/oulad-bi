"""Configuration via variables d'environnement. Aucun secret en dur."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = Path(os.environ.get("DATA_DIR", str(BACKEND_DIR / "data")))
SQLITE_PATH = Path(os.environ.get("SQLITE_PATH", str(BACKEND_DIR / "interventions.db")))
MODEL_PATH = Path(os.environ.get("MODEL_PATH", str(BACKEND_DIR / "ml" / "model.joblib")))

# Liste d'origines separees par des virgules, ex: "http://localhost:5173,https://mon-app.vercel.app"
ALLOWED_ORIGINS = [
    origine.strip()
    for origine in os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origine.strip()
]

SQLALCHEMY_DATABASE_URL = f"sqlite:///{SQLITE_PATH}"

# Fenetre "alerte precoce" utilisee pour les features d'engagement/evaluation :
# seules les 4 premieres semaines (resp. les soumissions avant le jour 28) sont
# agregees, pour que le risque reflete ce qu'on connaitrait reellement tot dans
# la presentation (et pas tout l'historique, qui inclurait des evenements
# posterieurs a un eventuel abandon -> fuite d'information).
RISK_SEMAINE_MAX = 4
RISK_JOUR_MAX = 28
