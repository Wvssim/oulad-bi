"""Etape 6 - Chargement des dimensions (schema dwh).

Execute dans l'ordre les scripts SQL sql/dwh/02_*.sql a 06_*.sql, qui
construisent dim_module, dim_etudiant, dim_evaluation, dim_activite_vle
et dim_temps a partir du schema stg (deja nettoye). Rejouable : chaque
script commence par DROP TABLE IF EXISTS.
"""

from __future__ import annotations

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]

SCRIPTS = [
    "sql/dwh/02_dim_module.sql",
    "sql/dwh/03_dim_etudiant.sql",
    "sql/dwh/04_dim_evaluation.sql",
    "sql/dwh/05_dim_activite_vle.sql",
    "sql/dwh/06_dim_temps.sql",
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
            print(f"Execution de {script} ...")
            cur.execute(chemin.read_text(encoding="utf-8"))
            table = chemin.stem.split("_", 1)[1]
            cur.execute(f"SELECT count(*) FROM dwh.{table}")
            print(f"  -> dwh.{table} : {cur.fetchone()[0]:,} lignes".replace(",", " "))

    conn.close()


if __name__ == "__main__":
    main()
