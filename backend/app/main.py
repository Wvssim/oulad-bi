from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import ALLOWED_ORIGINS
from app.data_loader import charger_donnees
from app.db import init_db
from app.routers import etudiants, file_action, health, interventions, kpis, modele, modules, predict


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
