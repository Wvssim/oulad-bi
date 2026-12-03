"""Agrege les Parquet OULAD en un seul JSON compact pour le dashboard
web de demonstration (hors perimetre officiel des 14 etapes : ceci ne
remplace pas l'entrepot PostgreSQL ni Power BI, c'est une prevue rapide
pendant que ces briques ne sont pas encore montees).
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parents[1]
PARQUET = RACINE / "data" / "parquet"
SORTIE = RACINE / "docs" / "profiling" / "dashboard_data.json"

ORDRE_RESULTAT = ["Distinction", "Pass", "Fail", "Withdrawn"]


def main() -> None:
    con = duckdb.connect()
    p = lambda nom: (PARQUET / f"{nom}.parquet").as_posix()

    data: dict = {}

    # --- Vue d'ensemble ---
    row = con.sql(
        f"""
        SELECT count(DISTINCT id_student), count(*),
               count(DISTINCT code_module), count(DISTINCT code_module || code_presentation)
        FROM '{p("studentInfo")}'
        """
    ).fetchone()
    data["kpi"] = {
        "etudiants_uniques": row[0],
        "inscriptions": row[1],
        "modules": row[2],
        "presentations": row[3],
    }

    # --- Repartition des resultats finaux (reussite / abandon) ---
    rows = con.sql(
        f"""
        SELECT final_result, count(*) AS n
        FROM '{p("studentInfo")}'
        GROUP BY final_result
        """
    ).fetchall()
    compte = {r[0]: r[1] for r in rows}
    data["resultats_globaux"] = {k: compte.get(k, 0) for k in ORDRE_RESULTAT}

    # --- Resultats par module ---
    rows = con.sql(
        f"""
        SELECT code_module, final_result, count(*) AS n
        FROM '{p("studentInfo")}'
        GROUP BY code_module, final_result
        ORDER BY code_module
        """
    ).fetchall()
    par_module: dict[str, dict[str, int]] = {}
    for module, resultat, n in rows:
        par_module.setdefault(module, {k: 0 for k in ORDRE_RESULTAT})[resultat] = n
    data["resultats_par_module"] = par_module

    # --- Resultats par tranche d'age et par genre (facteurs d'abandon) ---
    for colonne, cle in [("age_band", "resultats_par_age"), ("gender", "resultats_par_genre"),
                         ("disability", "resultats_par_handicap")]:
        rows = con.sql(
            f"""
            SELECT {colonne}, final_result, count(*) AS n
            FROM '{p("studentInfo")}'
            GROUP BY {colonne}, final_result
            """
        ).fetchall()
        groupe: dict[str, dict[str, int]] = {}
        for valeur, resultat, n in rows:
            groupe.setdefault(valeur, {k: 0 for k in ORDRE_RESULTAT})[resultat] = n
        data[cle] = groupe

    # --- Engagement VLE : clics moyens par jour relatif (toutes presentations) ---
    rows = con.sql(
        f"""
        SELECT date, sum(sum_click) AS clics, count(DISTINCT id_student) AS etudiants_actifs
        FROM '{p("studentVle")}'
        WHERE date BETWEEN -14 AND 270
        GROUP BY date
        ORDER BY date
        """
    ).fetchall()
    data["engagement_par_jour"] = [
        {"jour": d, "clics": c, "etudiants_actifs": e} for d, c, e in rows
    ]

    # --- Engagement moyen par resultat final (les etudiants qui abandonnent cliquent-ils moins ?) ---
    rows = con.sql(
        f"""
        SELECT si.final_result, avg(tot.total_clics) AS clics_moyens
        FROM (
            SELECT code_module, code_presentation, id_student, sum(sum_click) AS total_clics
            FROM '{p("studentVle")}'
            GROUP BY code_module, code_presentation, id_student
        ) tot
        JOIN '{p("studentInfo")}' si
          ON si.code_module = tot.code_module
         AND si.code_presentation = tot.code_presentation
         AND si.id_student = tot.id_student
        GROUP BY si.final_result
        """
    ).fetchall()
    compte = {r[0]: round(r[1], 1) for r in rows}
    data["engagement_moyen_par_resultat"] = {k: compte.get(k, 0) for k in ORDRE_RESULTAT}

    # --- Scores aux evaluations ---
    rows = con.sql(
        f"""
        WITH valides AS (
            SELECT TRY_CAST(score AS DOUBLE) AS score
            FROM '{p("studentAssessment")}'
        )
        SELECT CAST(floor(score / 10) * 10 AS INT) AS tranche, count(*) AS n
        FROM valides
        WHERE score IS NOT NULL
        GROUP BY tranche
        ORDER BY tranche
        """
    ).fetchall()
    data["distribution_scores"] = [{"tranche": t, "n": n} for t, n in rows]

    row = con.sql(
        f"""
        WITH valides AS (SELECT TRY_CAST(score AS DOUBLE) AS score FROM '{p("studentAssessment")}')
        SELECT avg(score), median(score) FROM valides WHERE score IS NOT NULL
        """
    ).fetchone()
    data["kpi"]["score_moyen"] = round(row[0], 1)
    data["kpi"]["score_median"] = round(row[1], 1)

    # --- Soumissions tardives (score rendu apres la date limite) ---
    row = con.sql(
        f"""
        SELECT
            sum(CASE WHEN sa.date_submitted > TRY_CAST(a.date AS BIGINT) THEN 1 ELSE 0 END) AS tardives,
            count(*) AS total
        FROM '{p("studentAssessment")}' sa
        JOIN '{p("assessments")}' a ON a.id_assessment = sa.id_assessment
        WHERE TRY_CAST(a.date AS BIGINT) IS NOT NULL
        """
    ).fetchone()
    data["kpi"]["pct_soumissions_tardives"] = round(100.0 * row[0] / row[1], 1)

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Donnees du dashboard ecrites dans {SORTIE.relative_to(RACINE)}")
    print(f"Taille : {SORTIE.stat().st_size / 1024:.1f} Ko")


if __name__ == "__main__":
    main()
