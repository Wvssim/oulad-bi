"""Etape 5 - Chargement du staging (schema PostgreSQL stg).

Lit les fichiers Parquet (sortie de l'etape 3), applique le nettoyage
reel (typage correct, placeholders "?" -> NULL, dedoublonnage par cle
naturelle, colonnes derivees), puis charge le resultat dans le schema
`stg` de PostgreSQL via l'extension DuckDB `postgres` (COPY en flux,
sans jamais materialiser studentVle entierement en memoire Python).

Rejouable : chaque table est droppee puis recreee (CREATE TABLE AS).
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
PARQUET = RACINE / "data" / "parquet"


def chemin_parquet(nom: str) -> str:
    return (PARQUET / f"{nom}.parquet").as_posix()


REQUETES_STAGING = {
    "stg_courses": f"""
        SELECT DISTINCT
            code_module,
            code_presentation,
            CAST(module_presentation_length AS INTEGER) AS longueur_presentation_jours
        FROM read_parquet('{chemin_parquet("courses")}')
    """,
    "stg_assessments": f"""
        SELECT * EXCLUDE (rang) FROM (
            SELECT
                CAST(id_assessment AS BIGINT) AS id_assessment,
                code_module,
                code_presentation,
                assessment_type,
                TRY_CAST(date AS INTEGER) AS jour_limite,
                CAST(weight AS DOUBLE) AS ponderation,
                row_number() OVER (PARTITION BY id_assessment ORDER BY id_assessment) AS rang
            FROM read_parquet('{chemin_parquet("assessments")}')
        ) WHERE rang = 1
    """,
    "stg_vle": f"""
        SELECT DISTINCT
            CAST(id_site AS BIGINT) AS id_site,
            code_module,
            code_presentation,
            activity_type,
            TRY_CAST(week_from AS INTEGER) AS semaine_debut,
            TRY_CAST(week_to AS INTEGER) AS semaine_fin
        FROM read_parquet('{chemin_parquet("vle")}')
    """,
    "stg_student_info": f"""
        SELECT * EXCLUDE (rang) FROM (
            SELECT
                code_module,
                code_presentation,
                CAST(id_student AS BIGINT) AS id_student,
                gender,
                region,
                highest_education,
                NULLIF(imd_band, '') AS imd_band,
                age_band,
                CAST(num_of_prev_attempts AS INTEGER) AS nb_tentatives_precedentes,
                CAST(studied_credits AS INTEGER) AS credits_etudies,
                disability,
                final_result,
                code_module || '_' || code_presentation AS id_presentation,
                row_number() OVER (
                    PARTITION BY code_module, code_presentation, id_student
                    ORDER BY id_student
                ) AS rang
            FROM read_parquet('{chemin_parquet("studentInfo")}')
        ) WHERE rang = 1
    """,
    "stg_student_registration": f"""
        SELECT * EXCLUDE (rang) FROM (
            SELECT
                code_module,
                code_presentation,
                CAST(id_student AS BIGINT) AS id_student,
                TRY_CAST(date_registration AS INTEGER) AS jour_inscription,
                TRY_CAST(date_unregistration AS INTEGER) AS jour_desinscription,
                TRY_CAST(date_unregistration AS INTEGER) IS NOT NULL AS a_abandonne,
                row_number() OVER (
                    PARTITION BY code_module, code_presentation, id_student
                    ORDER BY id_student
                ) AS rang
            FROM read_parquet('{chemin_parquet("studentRegistration")}')
        ) WHERE rang = 1
    """,
    "stg_student_assessment": f"""
        SELECT * EXCLUDE (rang) FROM (
            SELECT
                CAST(id_assessment AS BIGINT) AS id_assessment,
                CAST(id_student AS BIGINT) AS id_student,
                CAST(date_submitted AS INTEGER) AS jour_soumission,
                (is_banked = 1) AS banque_reponse,
                TRY_CAST(score AS DOUBLE) AS score,
                row_number() OVER (
                    PARTITION BY id_assessment, id_student ORDER BY id_student
                ) AS rang
            FROM read_parquet('{chemin_parquet("studentAssessment")}')
        ) WHERE rang = 1
    """,
    "stg_student_vle": f"""
        SELECT
            code_module,
            code_presentation,
            CAST(id_student AS BIGINT) AS id_student,
            CAST(id_site AS BIGINT) AS id_site,
            CAST(date AS INTEGER) AS jour,
            CAST(sum_click AS INTEGER) AS clics
        FROM read_parquet('{chemin_parquet("studentVle")}')
    """,
}


def main() -> None:
    load_dotenv(RACINE / ".env")

    dsn = (
        f"host={os.environ['DB_HOST']} port={os.environ['DB_PORT']} "
        f"dbname={os.environ['DB_NAME']} user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']}"
    )

    con = duckdb.connect()
    con.execute("INSTALL postgres")
    con.execute("LOAD postgres")
    con.execute(f"ATTACH '{dsn}' AS pg (TYPE postgres)")

    for table, requete in REQUETES_STAGING.items():
        print(f"Chargement de stg.{table} ...")
        con.execute(f"DROP TABLE IF EXISTS pg.stg.{table}")
        con.execute(f"CREATE TABLE pg.stg.{table} AS {requete}")
        n = con.execute(f"SELECT count(*) FROM pg.stg.{table}").fetchone()[0]
        print(f"  -> {n:,} lignes".replace(",", " "))

    # Quelques indicateurs de nettoyage, pour preuve que le "?" est bien gere
    scores_nuls = con.execute(
        "SELECT count(*) FROM pg.stg.stg_student_assessment WHERE score IS NULL"
    ).fetchone()[0]
    dates_nulles = con.execute(
        "SELECT count(*) FROM pg.stg.stg_assessments WHERE jour_limite IS NULL"
    ).fetchone()[0]
    print(f"Scores devenus NULL (etaient '?') : {scores_nuls}")
    print(f"Dates limites NULL (examens finaux, '?') : {dates_nulles}")


if __name__ == "__main__":
    main()
