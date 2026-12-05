"""Etape 8 - Agregat hebdomadaire d'engagement (dwh.agg_engagement_semaine).

Pre-calcule, pour chaque etudiant x module-presentation x semaine, le
nombre de clics et de ressources distinctes consultees. Sert a accelerer
les visuels Power BI qui montrent l'evolution de l'engagement dans le
temps, sans re-scanner fact_engagement (10,7 M lignes) a chaque filtre.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
SCRIPT = RACINE / "sql" / "dwh" / "10_agg_engagement_semaine.sql"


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
        cur.execute("SELECT count(*) FROM dwh.agg_engagement_semaine")
        n = cur.fetchone()[0]
        print(f"  -> dwh.agg_engagement_semaine : {n:,} lignes en {duree:.1f}s".replace(",", " "))

    conn.close()


if __name__ == "__main__":
    main()
