"""Etape 4 - Initialisation de la base PostgreSQL.

Se connecte avec les identifiants de .env et execute les scripts de
creation des 3 schemas (raw, stg, dwh) definis dans sql/raw, sql/stg,
sql/dwh. Rejouable : les CREATE SCHEMA IF NOT EXISTS ne font rien si
les schemas existent deja.
"""

from __future__ import annotations

from pathlib import Path

import psycopg2
from dotenv import load_dotenv
import os

RACINE = Path(__file__).resolve().parents[1]
SCRIPTS_SQL = [
    RACINE / "sql" / "raw" / "01_schema_raw.sql",
    RACINE / "sql" / "stg" / "01_schema_stg.sql",
    RACINE / "sql" / "dwh" / "01_schema_dwh.sql",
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

    try:
        with conn.cursor() as cur:
            for chemin in SCRIPTS_SQL:
                print(f"Execution de {chemin.relative_to(RACINE)} ...")
                cur.execute(chemin.read_text(encoding="utf-8"))

            cur.execute(
                "SELECT schema_name FROM information_schema.schemata "
                "WHERE schema_name IN ('raw', 'stg', 'dwh') ORDER BY schema_name"
            )
            schemas = [r[0] for r in cur.fetchall()]
            print(f"Schemas presents dans {os.environ['DB_NAME']} : {schemas}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
