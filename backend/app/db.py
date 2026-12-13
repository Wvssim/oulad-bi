"""Connexion SQLite - exclusivement pour la table intervention.

Aucune donnee du DWH n'est stockee ou modifiee ici : les CSV exportes du
DWH sont lus en lecture seule par app.data_loader.
"""

from __future__ import annotations

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import SQLALCHEMY_DATABASE_URL

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrer_colonnes() -> None:
    """Ajoute les colonnes manquantes sans perdre les donnees existantes."""
    migrations = [
        "ALTER TABLE intervention ADD COLUMN resultat_suivi TEXT",
    ]
    with engine.connect() as conn:
        for sql in migrations:
            try:
                conn.execute(text(sql))
                conn.commit()
            except Exception:
                # La colonne existe deja ou la table n'existe pas encore
                pass


def init_db() -> None:
    from app import models_db  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrer_colonnes()
