from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import ALLOWED_ORIGINS
from app.data_loader import charger_donnees
from app.db import init_db
from app.routers import cohorte, etudiants, file_action, health, interventions, kpis, modele, modules, predict

# Répertoire du build Vite (optionnel : absent en dev ou en test)
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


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

# Sert les assets statiques Vite puis le SPA index.html en fallback
if _FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    async def serve_root() -> FileResponse:
        return FileResponse(str(_FRONTEND_DIST / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        return FileResponse(str(_FRONTEND_DIST / "index.html"))
