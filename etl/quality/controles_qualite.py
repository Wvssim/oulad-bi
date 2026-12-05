"""Etape 10 - Controles qualite C1 a C8.

Verifie des proprietes concretes des donnees chargees dans PostgreSQL
(stg et dwh), au-dela de ce que les contraintes SQL (PK/FK) garantissent
deja. Ecrit un rapport Markdown dans docs/qualite/ et renvoie un code de
sortie non-nul si un controle bloquant echoue.
"""

from __future__ import annotations

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[2]
BRUT = RACINE / "data" / "raw"
RAPPORT = RACINE / "docs" / "qualite" / "rapport_controles_qualite.md"

CSV_VERS_STG = {
    "courses": "stg_courses",
    "assessments": "stg_assessments",
    "vle": "stg_vle",
    "studentInfo": "stg_student_info",
    "studentRegistration": "stg_student_registration",
    "studentAssessment": "stg_student_assessment",
    "studentVle": "stg_student_vle",
}


def compter_lignes_csv(nom: str) -> int:
    chemin = BRUT / f"{nom}.csv"
    with open(chemin, "r", encoding="utf-8") as f:
        return sum(1 for _ in f) - 1  # moins l'en-tete


def main() -> int:
    load_dotenv(RACINE / ".env")
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    cur = conn.cursor()

    resultats: list[dict] = []

    def controle(code: str, titre: str, ok: bool, detail: str) -> None:
        resultats.append({"code": code, "titre": titre, "ok": ok, "detail": detail})
        print(f"[{'OK' if ok else 'ECHEC'}] {code} - {titre} : {detail}")

    # C1 - Volumetrie : stg = CSV brut (aucune ligne perdue par l'ETL)
    ecarts = []
    for csv_nom, table in CSV_VERS_STG.items():
        n_csv = compter_lignes_csv(csv_nom)
        cur.execute(f"SELECT count(*) FROM stg.{table}")
        n_stg = cur.fetchone()[0]
        if n_csv != n_stg:
            ecarts.append(f"{csv_nom} : CSV={n_csv} vs stg={n_stg}")
    controle(
        "C1", "Volumetrie CSV -> stg",
        not ecarts,
        "toutes les tables correspondent" if not ecarts else "; ".join(ecarts),
    )

    # C2 - Unicite des cles dans les dimensions
    dims_cles = {
        "dim_module": "code_module, code_presentation",
        "dim_etudiant": "id_etudiant",
        "dim_evaluation": "id_evaluation",
        "dim_activite_vle": "id_activite_vle",
    }
    doublons = []
    for table, cle in dims_cles.items():
        cur.execute(
            f"SELECT count(*) FROM (SELECT {cle} FROM dwh.{table} GROUP BY {cle} HAVING count(*) > 1) t"
        )
        n = cur.fetchone()[0]
        if n > 0:
            doublons.append(f"{table} : {n} cles dupliquees")
    controle(
        "C2", "Unicite des cles dimensionnelles",
        not doublons,
        "aucune cle dupliquee" if not doublons else "; ".join(doublons),
    )

    # C3 - Integrite referentielle (orphelins), au-dela des FK deja appliquees
    orphelins = []
    verifs = [
        ("fact_resultat", "id_etudiant", "dim_etudiant", "id_etudiant"),
        ("fact_resultat", "id_module_presentation", "dim_module", "id_module_presentation"),
        ("fact_evaluation", "id_evaluation", "dim_evaluation", "id_evaluation"),
        ("fact_engagement", "id_activite_vle", "dim_activite_vle", "id_activite_vle"),
    ]
    for fait, col_f, dim, col_d in verifs:
        cur.execute(
            f"""SELECT count(*) FROM dwh.{fait} f
                LEFT JOIN dwh.{dim} d ON d.{col_d} = f.{col_f}
                WHERE d.{col_d} IS NULL"""
        )
        n = cur.fetchone()[0]
        if n > 0:
            orphelins.append(f"{fait}.{col_f} : {n} lignes orphelines")
    controle(
        "C3", "Integrite referentielle faits -> dimensions",
        not orphelins,
        "aucune ligne orpheline" if not orphelins else "; ".join(orphelins),
    )

    # C4 - Plages de valeurs valides
    hors_plage = []
    cur.execute("SELECT count(*) FROM stg.stg_student_assessment WHERE score IS NOT NULL AND (score < 0 OR score > 100)")
    n = cur.fetchone()[0]
    if n:
        hors_plage.append(f"score hors [0,100] : {n}")
    cur.execute("SELECT count(*) FROM dwh.dim_evaluation WHERE ponderation < 0 OR ponderation > 200")
    n = cur.fetchone()[0]
    if n:
        hors_plage.append(f"ponderation hors [0,200] : {n}")
    cur.execute("SELECT count(*) FROM dwh.fact_engagement WHERE clics < 0")
    n = cur.fetchone()[0]
    if n:
        hors_plage.append(f"clics negatifs : {n}")
    cur.execute("SELECT count(*) FROM dwh.fact_resultat WHERE nb_tentatives_precedentes < 0 OR credits_etudies <= 0")
    n = cur.fetchone()[0]
    if n:
        hors_plage.append(f"tentatives/credits invalides : {n}")
    controle(
        "C4", "Plages de valeurs valides",
        not hors_plage,
        "toutes les valeurs dans les plages attendues" if not hors_plage else "; ".join(hors_plage),
    )

    # C5 - Valeurs critiques non nulles
    nuls_critiques = []
    cur.execute("SELECT count(*) FROM dwh.fact_resultat WHERE resultat_final IS NULL")
    n = cur.fetchone()[0]
    if n:
        nuls_critiques.append(f"resultat_final NULL : {n}")
    cur.execute("SELECT count(*) FROM dwh.fact_resultat WHERE id_etudiant IS NULL OR id_module_presentation IS NULL")
    n = cur.fetchone()[0]
    if n:
        nuls_critiques.append(f"cles manquantes fact_resultat : {n}")
    controle(
        "C5", "Valeurs critiques non nulles",
        not nuls_critiques,
        "aucune valeur critique manquante" if not nuls_critiques else "; ".join(nuls_critiques),
    )

    # C6 - Coherence des ponderations d'evaluation (TMA+CMA = 100, sauf anomalie connue GGG)
    cur.execute(
        """
        SELECT code_module, code_presentation,
               sum(ponderation) FILTER (WHERE type_evaluation IN ('TMA', 'CMA')) AS poids_continu
        FROM dwh.dim_evaluation
        GROUP BY code_module, code_presentation
        """
    )
    anomalies_poids = [
        f"{m} {p} : {w}" for m, p, w in cur.fetchall() if w is not None and w != 100 and m != "GGG"
    ]
    controle(
        "C6", "Coherence des ponderations (TMA+CMA = 100)",
        not anomalies_poids,
        "100 partout (hors anomalie documentee GGG, evaluations continues a poids 0)"
        if not anomalies_poids else "; ".join(anomalies_poids),
    )

    # C7 - Coherence inscription / desinscription
    cur.execute(
        "SELECT count(*) FROM dwh.fact_resultat WHERE jour_desinscription IS NOT NULL AND jour_inscription IS NOT NULL AND jour_desinscription < jour_inscription"
    )
    n = cur.fetchone()[0]
    controle(
        "C7", "Coherence jour_inscription <= jour_desinscription",
        n == 0,
        "coherent" if n == 0 else f"{n} inscriptions avec desinscription avant inscription",
    )

    # C8 - Coherence des agregats (rien perdu ni invente lors de la pre-agregation)
    cur.execute("SELECT count(*) FROM stg.stg_student_info")
    n_stg_info = cur.fetchone()[0]
    cur.execute("SELECT count(*) FROM dwh.fact_resultat")
    n_fact_resultat = cur.fetchone()[0]
    cur.execute("SELECT sum(clics) FROM dwh.fact_engagement")
    total_clics_fait = cur.fetchone()[0]
    cur.execute("SELECT sum(total_clics) FROM dwh.agg_engagement_semaine")
    total_clics_agg = cur.fetchone()[0]
    ok_c8 = (n_stg_info == n_fact_resultat) and (total_clics_fait == total_clics_agg)
    controle(
        "C8", "Coherence des totaux (fait <-> agregat)",
        ok_c8,
        f"fact_resultat={n_fact_resultat} (stg={n_stg_info}), "
        f"clics fact={total_clics_fait} = clics agg={total_clics_agg}" if ok_c8 else
        f"ECART : fact_resultat={n_fact_resultat} vs stg={n_stg_info} ; "
        f"clics fact={total_clics_fait} vs agg={total_clics_agg}",
    )

    conn.close()

    # --- rapport ---
    lignes = ["# Rapport des controles qualite (C1-C8)", ""]
    nb_ok = sum(1 for r in resultats if r["ok"])
    lignes.append(f"**{nb_ok}/{len(resultats)} controles passes.**")
    lignes.append("")
    lignes.append("| Code | Controle | Statut | Detail |")
    lignes.append("|---|---|---|---|")
    for r in resultats:
        statut = "✅ OK" if r["ok"] else "❌ ECHEC"
        lignes.append(f"| {r['code']} | {r['titre']} | {statut} | {r['detail']} |")

    RAPPORT.parent.mkdir(parents=True, exist_ok=True)
    RAPPORT.write_text("\n".join(lignes), encoding="utf-8")
    print(f"\nRapport ecrit dans {RAPPORT.relative_to(RACINE)}")

    return 0 if nb_ok == len(resultats) else 1


if __name__ == "__main__":
    raise SystemExit(main())
