"""Schemas Pydantic (contrats d'API)."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class KPIResponse(BaseModel):
    nb_etudiants: int
    nb_inscriptions: int
    taux_reussite: float
    taux_abandon: float
    taux_echec: float
    repartition_resultats: dict[str, int]


class ReussiteAbandonParModule(BaseModel):
    id_module_presentation: int
    code_module: str
    code_presentation: str
    annee: int
    nb_inscriptions: int
    taux_reussite: float
    taux_abandon: float
    taux_echec: float


class ModuleOut(BaseModel):
    id_module_presentation: int
    code_module: str
    code_presentation: str
    annee: int
    periode: str
    mois_debut: str | None
    longueur_presentation_jours: int


class InscriptionOut(BaseModel):
    id_resultat: int
    id_etudiant: int
    id_module_presentation: int
    code_module: str
    code_presentation: str
    annee: int
    genre: str
    resultat_final: str
    nb_tentatives_precedentes: int
    credits_etudies: int
    risk_score: float


class EtudiantListeOut(BaseModel):
    items: list[InscriptionOut]
    total: int
    page: int
    taille_page: int


class EngagementSemaineOut(BaseModel):
    semaine: int
    total_clics: int
    nb_evenements: int


class InterventionOut(BaseModel):
    id: int
    id_etudiant: int
    id_module_presentation: int | None
    type: str
    note: str
    statut: str
    resultat_suivi: str | None = None
    cree_le: dt.datetime
    maj_le: dt.datetime

    model_config = ConfigDict(from_attributes=True)


class EtudiantDetailOut(BaseModel):
    id_etudiant: int
    genre: str
    situation_handicap: str
    inscriptions: list[InscriptionOut]
    engagement: list[EngagementSemaineOut]
    interventions: list[InterventionOut]


class InterventionCreate(BaseModel):
    id_etudiant: int
    id_module_presentation: int | None = None
    type: str = Field(min_length=1, max_length=32)
    note: str = ""
    statut: str = "ouverte"
    resultat_suivi: str | None = None


class InterventionUpdate(BaseModel):
    type: str | None = Field(default=None, min_length=1, max_length=32)
    note: str | None = None
    statut: str | None = None
    resultat_suivi: str | None = None


class PredictRequest(BaseModel):
    id_etudiant: int
    id_module_presentation: int


class PredictResponse(BaseModel):
    id_etudiant: int
    id_module_presentation: int
    risk_score: float
    source: str
    raisons: list[str] = Field(default_factory=list)
    version_modele: str = "v1"
    fenetre: str = "semaine <= 4"
