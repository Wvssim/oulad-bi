"""Etape 3 - Conversion des CSV bruts en Parquet.

`studentVle.csv` (10,7 M lignes) est converti via DuckDB en PRAGMA de
lecture par blocs (`preserve_insertion_order=false`) : DuckDB lit et
ecrit le fichier en flux, sans jamais materialiser la table entiere en
memoire Python. Les six autres fichiers sont petits et convertis tels
quels pour simplifier les lectures ulterieures (profilage, tableau de
bord rapide).
"""

from __future__ import annotations

from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parents[2]
BRUT = RACINE / "data" / "raw"
PARQUET = RACINE / "data" / "parquet"

TABLES = [
    "courses",
    "assessments",
    "vle",
    "studentInfo",
    "studentRegistration",
    "studentAssessment",
    "studentVle",
]


def main() -> None:
    PARQUET.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")  # autorise le traitement hors memoire par blocs

    for nom in TABLES:
        source = BRUT / f"{nom}.csv"
        destination = PARQUET / f"{nom}.parquet"
        print(f"Conversion {source.name} -> {destination.name} ...")
        con.execute(
            f"""
            COPY (SELECT * FROM read_csv('{source.as_posix()}'))
            TO '{destination.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
            """
        )
        taille_mo = destination.stat().st_size / (1024 * 1024)
        print(f"  -> {taille_mo:.1f} Mo")

    print("Conversion terminée.")


if __name__ == "__main__":
    main()
