"""Modele SQLAlchemy de la table intervention (seule table inscriptible)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

STATUTS_VALIDES = ("ouverte", "en_cours", "cloturee")
TYPES_VALIDES = ("appel", "email", "rendez_vous", "signalement", "autre")
RESULTATS_SUIVI_VALIDES = ("joint", "non_joint", "amelioration_constatee", "sans_suite", None)


def _maintenant_utc() -> dt.datetime:
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


class Intervention(Base):
    __tablename__ = "intervention"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_etudiant: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    id_module_presentation: Mapped[int | None] = mapped_column(Integer, nullable=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    statut: Mapped[str] = mapped_column(String(16), nullable=False, default="ouverte")
    resultat_suivi: Mapped[str | None] = mapped_column(String(32), nullable=True, default=None)
    cree_le: Mapped[dt.datetime] = mapped_column(DateTime, default=_maintenant_utc)
    maj_le: Mapped[dt.datetime] = mapped_column(
        DateTime, default=_maintenant_utc, onupdate=_maintenant_utc
    )
