"""Chargement de dwh.fact_engagement seul (sql/dwh/09_fact_engagement.sql).

Extrait de etl/facts/charger_faits.py : dans le pipeline orchestre par
Airflow, fact_resultat et fact_evaluation sont desormais construits par dbt
(dbt/models/marts/). Seule fact_engagement (10,7 M lignes, partitionnee par
PARTITION BY RANGE - DDL que la materialisation `table` standard de dbt ne
gere pas) reste chargee par ce script SQL brut, execute entre les deux
passes dbt du DAG (apres les dimensions, avant agg_engagement_semaine).
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
SCRIPT = RACINE / "sql" / "dwh" / "09_fact_engagement.sql"


def main() -> None:
    load_dotenv(RACINE / ".env")
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    conn.autocommit = True

    with conn.cursor() as cur:
        print(f"Execution de {SCRIPT.relative_to(RACINE)} ...")
        debut = time.time()
        cur.execute(SCRIPT.read_text(encoding="utf-8"))
        duree = time.time() - debut
        cur.execute("SELECT count(*) FROM dwh.fact_engagement")
        n = cur.fetchone()[0]
        print(f"  -> dwh.fact_engagement : {n:,} lignes en {duree:.1f}s".replace(",", " "))

    conn.close()


if __name__ == "__main__":
    main()
