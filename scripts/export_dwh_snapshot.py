"""Exporte un instantane en lecture seule du DWH reel vers backend/data/.

Lit directement PostgreSQL (schema dwh) et ecrit les tables necessaires a
l'application de gestion en CSV. fact_engagement n'est jamais exporte (trop
volumineux, hors perimetre de l'app). Rejouable : ecrase les CSV existants
avec les valeurs actuelles du DWH.

Usage : python scripts/export_dwh_snapshot.py
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

RACINE = Path(__file__).resolve().parents[1]
DEST = RACINE / "backend" / "data"

TABLES = {
    "dim_etudiant": "SELECT id_etudiant, genre, situation_handicap FROM dwh.dim_etudiant",
    "dim_module": """
        SELECT id_module_presentation, code_module, code_presentation,
               longueur_presentation_jours, annee, periode, mois_debut
        FROM dwh.dim_module
    """,
    "fact_resultat": """
        SELECT id_resultat, id_etudiant, id_module_presentation, region,
               highest_education, imd_band, age_band, nb_tentatives_precedentes,
               credits_etudies, resultat_final, jour_inscription,
               jour_desinscription, a_abandonne
        FROM dwh.fact_resultat
    """,
    "fact_evaluation": """
        SELECT id_fait_evaluation, id_etudiant, id_evaluation,
               id_module_presentation, jour_soumission, score,
               banque_reponse, en_retard
        FROM dwh.fact_evaluation
    """,
    "agg_engagement_semaine": """
        SELECT id_etudiant, id_module_presentation, semaine, nb_evenements,
               total_clics, nb_ressources_distinctes
        FROM dwh.agg_engagement_semaine
    """,
}


def main() -> None:
    load_dotenv(RACINE / ".env")
    DEST.mkdir(parents=True, exist_ok=True)

    url = (
        f"postgresql+psycopg2://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
        f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/{os.environ['DB_NAME']}"
    )
    engine = create_engine(url)
    try:
        for nom, requete in TABLES.items():
            df = pd.read_sql(requete, engine)
            chemin = DEST / f"{nom}.csv"
            df.to_csv(chemin, index=False)
            print(f"{nom}: {len(df)} lignes -> {chemin}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
