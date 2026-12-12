"""Etape 4bis - Chargement de la zone brute reelle (schema PostgreSQL raw).

Jusqu'ici le schema `raw` etait cree (sql/raw/01_schema_raw.sql) mais jamais
peuple : le staging lisait directement les Parquet locaux. dbt ne peut
transformer que des donnees deja dans l'entrepot (adaptateur dbt-postgres) :
ce script copie donc les 7 tables Parquet telles quelles (aucune
transformation, aucun renommage de colonne) dans `raw.raw_*`, via
l'extension DuckDB `postgres` en flux (meme technique que
etl/staging/charger_staging.py), sans jamais materialiser studentVle
(10,7 M lignes) entierement en memoire Python.

Rejouable : chaque table est droppee puis recreee (CREATE TABLE AS).
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
PARQUET = RACINE / "data" / "parquet"

TABLES = {
    "raw_courses": "courses",
    "raw_assessments": "assessments",
    "raw_vle": "vle",
    "raw_student_info": "studentInfo",
    "raw_student_registration": "studentRegistration",
    "raw_student_assessment": "studentAssessment",
    "raw_student_vle": "studentVle",
}


def chemin_parquet(nom: str) -> str:
    return (PARQUET / f"{nom}.parquet").as_posix()


def main() -> None:
    load_dotenv(RACINE / ".env")

    dsn = (
        f"host={os.environ['DB_HOST']} port={os.environ['DB_PORT']} "
        f"dbname={os.environ['DB_NAME']} user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']}"
    )

    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")
    con.execute("INSTALL postgres")
    con.execute("LOAD postgres")
    con.execute(f"ATTACH '{dsn}' AS pg (TYPE postgres)")

    for table_raw, nom_parquet in TABLES.items():
        print(f"Chargement de raw.{table_raw} ...")
        con.execute(f"DROP TABLE IF EXISTS pg.raw.{table_raw}")
        con.execute(
            f"CREATE TABLE pg.raw.{table_raw} AS "
            f"SELECT * FROM read_parquet('{chemin_parquet(nom_parquet)}')"
        )
        n = con.execute(f"SELECT count(*) FROM pg.raw.{table_raw}").fetchone()[0]
        print(f"  -> {n:,} lignes".replace(",", " "))


if __name__ == "__main__":
    main()
