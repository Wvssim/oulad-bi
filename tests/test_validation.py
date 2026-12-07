"""Etape 13 - Tests de validation V1 a V6.

Teste l'ensemble de la chaine (CSV bruts -> stg -> dwh -> agregats) de
bout en bout. Necessite que PostgreSQL tourne et que le pipeline ait
deja ete charge (etl/staging, etl/dimensions, etl/facts,
etl/aggregates). Lance avec : pytest tests/test_validation.py -v
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psycopg2
import pytest
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
BRUT = RACINE / "data" / "raw"

load_dotenv(RACINE / ".env")


@pytest.fixture(scope="module")
def conn():
    # autocommit=True : chaque requete de lecture ne doit jamais laisser de
    # transaction ouverte (sinon elle garde un verrou et bloque les DROP
    # TABLE du pipeline rejoue par les tests suivants, notamment V6).
    connexion = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    connexion.autocommit = True
    yield connexion
    connexion.close()


def compter_lignes_csv(nom: str) -> int:
    with open(BRUT / f"{nom}.csv", "r", encoding="utf-8") as f:
        return sum(1 for _ in f) - 1


# V1 - Volumetrie brute : les 7 CSV ont le volume attendu (README)
VOLUMES_ATTENDUS = {
    "courses": 22,
    "assessments": 206,
    "vle": 6364,
    "studentInfo": 32593,
    "studentRegistration": 32593,
    "studentAssessment": 173912,
    "studentVle": 10655280,
}


@pytest.mark.parametrize("nom,attendu", VOLUMES_ATTENDUS.items())
def test_v1_volumetrie_brute(nom, attendu):
    assert compter_lignes_csv(nom) == attendu


# V2 - Staging nettoye : plus aucune valeur "?" residuelle
def test_v2_staging_sans_placeholder(conn):
    cur = conn.cursor()
    cur.execute("SELECT count(*) FROM stg.stg_student_assessment WHERE score::text = '?'")
    assert cur.fetchone()[0] == 0
    cur.execute("SELECT count(*) FROM stg.stg_assessments WHERE jour_limite::text = '?'")
    assert cur.fetchone()[0] == 0


# V3 - Integrite du schema en etoile : aucune ligne orpheline
@pytest.mark.parametrize(
    "fait,col_f,dim,col_d",
    [
        ("fact_resultat", "id_etudiant", "dim_etudiant", "id_etudiant"),
        ("fact_resultat", "id_module_presentation", "dim_module", "id_module_presentation"),
        ("fact_evaluation", "id_evaluation", "dim_evaluation", "id_evaluation"),
        ("fact_engagement", "id_activite_vle", "dim_activite_vle", "id_activite_vle"),
    ],
)
def test_v3_integrite_referentielle(conn, fait, col_f, dim, col_d):
    cur = conn.cursor()
    cur.execute(
        f"""SELECT count(*) FROM dwh.{fait} f
            LEFT JOIN dwh.{dim} d ON d.{col_d} = f.{col_f}
            WHERE d.{col_d} IS NULL"""
    )
    assert cur.fetchone()[0] == 0


# V4 - Les 8 controles qualite (etape 10) passent tous
def test_v4_controles_qualite_c1_a_c8():
    resultat = subprocess.run(
        [sys.executable, str(RACINE / "etl" / "quality" / "controles_qualite.py")],
        cwd=RACINE,
        capture_output=True,
        text=True,
    )
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr


# V5 - Coherence agregat / detail : rien n'est perdu ni invente en pre-agregeant
def test_v5_coherence_agregat_hebdomadaire(conn):
    cur = conn.cursor()
    cur.execute("SELECT sum(clics) FROM dwh.fact_engagement")
    total_detail = cur.fetchone()[0]
    cur.execute("SELECT sum(total_clics) FROM dwh.agg_engagement_semaine")
    total_agrege = cur.fetchone()[0]
    assert total_detail == total_agrege


def _compter_stg_student_vle() -> int:
    # Connexion courte, fermee immediatement : aucune transaction ne doit
    # rester ouverte pendant que le sous-processus DROP/recree les tables.
    cx = psycopg2.connect(
        host=os.environ["DB_HOST"], port=os.environ["DB_PORT"], dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
    )
    try:
        cur = cx.cursor()
        cur.execute("SELECT count(*) FROM stg.stg_student_vle")
        return cur.fetchone()[0]
    finally:
        cx.close()


# V6 - Reproductibilite : rejouer le staging ne change pas les comptes (idempotence)
def test_v6_staging_rejouable():
    avant = _compter_stg_student_vle()

    resultat = subprocess.run(
        [sys.executable, str(RACINE / "etl" / "staging" / "charger_staging.py")],
        cwd=RACINE, capture_output=True, text=True,
    )
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr

    apres = _compter_stg_student_vle()
    assert avant == apres
