from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import ALLOWED_ORIGINS
from app.data_loader import charger_donnees
from app.db import init_db
from app.routers import cohorte, etudiants, file_action, health, interventions, kpis, modele, modules, predict

logger = logging.getLogger(__name__)

# Cherche le dist Vite dans plusieurs emplacements possibles (dev vs Docker)
_CANDIDATES = [
    Path("/app/frontend/dist"),
    Path(__file__).resolve().parents[2] / "frontend" / "dist",
    Path(__file__).resolve().parents[1] / "frontend" / "dist",
]
_FRONTEND_DIST: Path | None = next((p for p in _CANDIDATES if p.is_dir()), None)
logger.info("Frontend dist: %s (trouvé: %s)", _FRONTEND_DIST, _FRONTEND_DIST is not None)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    charger_donnees()
    yield


app = FastAPI(
    title="API de gestion OULAD",
    description="Backend en lecture seule sur l'entrepot OULAD (instantane CSV) + interventions (SQLite).",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(kpis.router)
app.include_router(modules.router)
app.include_router(etudiants.router)
app.include_router(interventions.router)
app.include_router(predict.router)
app.include_router(modele.router)
app.include_router(file_action.router)
app.include_router(cohorte.router)

# Route de diagnostic (à supprimer après validation Railway)
@app.get("/_debug", include_in_schema=False)
async def debug_dist() -> JSONResponse:
    info: dict = {
        "cwd": os.getcwd(),
        "file": str(Path(__file__).resolve()),
        "candidates": [str(p) for p in _CANDIDATES],
        "found": str(_FRONTEND_DIST),
    }
    if _FRONTEND_DIST:
        try:
            info["contents"] = os.listdir(str(_FRONTEND_DIST))
        except Exception as exc:
            info["error"] = str(exc)
    return JSONResponse(info)

# Sert les assets statiques Vite puis le SPA index.html en fallback
if _FRONTEND_DIST is not None:
    dist_assets = _FRONTEND_DIST / "assets"
    if dist_assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(dist_assets)), name="assets")

    _INDEX_PATH = _FRONTEND_DIST / "index.html"

    def _serve_index() -> HTMLResponse:
        content = _INDEX_PATH.read_bytes()
        return HTMLResponse(
            content=content,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/", include_in_schema=False)
    async def serve_root() -> HTMLResponse:
        return _serve_index()

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> HTMLResponse:
        return _serve_index()
