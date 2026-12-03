"""Etape 7 - Chargement des faits (schema dwh).

Execute dans l'ordre sql/dwh/07_*.sql a 09_*.sql : fact_resultat,
fact_evaluation, fact_engagement (10,7 M lignes, la plus volumineuse).
Tout le travail se fait cote PostgreSQL (SQL pur), aucune ligne n'est
chargee en memoire Python.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]

SCRIPTS = [
    "sql/dwh/07_fact_resultat.sql",
    "sql/dwh/08_fact_evaluation.sql",
    "sql/dwh/09_fact_engagement.sql",
]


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
        for script in SCRIPTS:
            chemin = RACINE / script
            table = chemin.stem.split("_", 1)[1]
            print(f"Execution de {script} ...")
            debut = time.time()
            cur.execute(chemin.read_text(encoding="utf-8"))
            duree = time.time() - debut
            cur.execute(f"SELECT count(*) FROM dwh.{table}")
            n = cur.fetchone()[0]
            print(f"  -> dwh.{table} : {n:,} lignes en {duree:.1f}s".replace(",", " "))

    conn.close()


if __name__ == "__main__":
    main()
