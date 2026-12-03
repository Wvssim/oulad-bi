"""Etape 2 - Profilage des sources OULAD avec DuckDB.

Lit les 7 CSV bruts directement (sans les charger entierement en memoire :
DuckDB travaille en flux / hors memoire sur les CSV), calcule pour chaque
table le nombre de lignes, les types inferes, le taux de valeurs manquantes
par colonne et, pour les colonnes cles, la cardinalite. Ecrit un rapport
Markdown dans docs/profiling/.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parents[2]
BRUT = RACINE / "data" / "raw"
RAPPORT = RACINE / "docs" / "profiling" / "rapport_profilage.md"

TABLES = [
    "courses",
    "assessments",
    "vle",
    "studentInfo",
    "studentRegistration",
    "studentAssessment",
    "studentVle",
]


def profiler_table(con: duckdb.DuckDBPyConnection, nom: str) -> str:
    chemin = BRUT / f"{nom}.csv"
    rel = con.read_csv(str(chemin))
    n_lignes = con.sql(f"SELECT count(*) FROM rel").fetchone()[0]

    lignes_md = [f"### `{nom}.csv` — {n_lignes:,} lignes".replace(",", " ")]
    lignes_md.append("")
    lignes_md.append("| Colonne | Type inféré | % valeurs manquantes | Cardinalité |")
    lignes_md.append("|---|---|---|---|")

    for col, typ in zip(rel.columns, rel.types):
        stats = con.sql(
            f"""
            SELECT
                sum(CASE WHEN "{col}" IS NULL THEN 1 ELSE 0 END) AS n_null,
                count(DISTINCT "{col}") AS n_distinct
            FROM rel
            """
        ).fetchone()
        n_null, n_distinct = stats
        pct_null = 100.0 * n_null / n_lignes if n_lignes else 0.0
        lignes_md.append(f"| {col} | {typ} | {pct_null:.2f}% | {n_distinct:,} |".replace(",", " "))

    return "\n".join(lignes_md)


def main() -> None:
    con = duckdb.connect()
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    sections = [
        "# Rapport de profilage des sources OULAD",
        "",
        f"Généré le {horodatage} avec DuckDB {duckdb.__version__} sur les CSV bruts de `data/raw/`.",
        "",
    ]

    for nom in TABLES:
        print(f"Profilage de {nom}.csv ...")
        sections.append(profiler_table(con, nom))
        sections.append("")

    RAPPORT.parent.mkdir(parents=True, exist_ok=True)
    RAPPORT.write_text("\n".join(sections), encoding="utf-8")
    print(f"Rapport écrit dans {RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
