"""DAG d'orchestration du pipeline OULAD (brut -> raw -> dbt -> qualite).

Remplace l'execution manuelle, script par script, decrite dans le README :
profilage -> conversion Parquet -> initialisation des schemas -> chargement
de la zone brute reelle -> transformations dbt (staging + dimensions +
fact_resultat/fact_evaluation) -> chargement de fact_engagement (hors
perimetre dbt, partitionnement natif) -> agregat hebdomadaire (dbt) ->
tests dbt -> controles qualite C1-C8 -> suite de validation pytest V1-V6.

Le depot est monte dans le conteneur a /opt/airflow/project (voir
docker-compose.yml) ; tous les chemins ci-dessous sont relatifs a cette
racine.
"""

from __future__ import annotations

import pendulum
from airflow.models.dag import DAG
from airflow.providers.standard.operators.bash import BashOperator

PROJET = "/opt/airflow/project"
PYTHON = "python"

with DAG(
    dag_id="oulad_pipeline",
    description="Pipeline OULAD : brut -> raw -> dbt -> qualite -> validation",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["oulad", "dbt", "etl"],
) as dag:

    profile_sources = BashOperator(
        task_id="profile_sources",
        bash_command=f"cd {PROJET} && {PYTHON} etl/profiling/profile_sources.py",
    )

    convert_to_parquet = BashOperator(
        task_id="convert_to_parquet",
        bash_command=f"cd {PROJET} && {PYTHON} etl/conversion/convert_to_parquet.py",
    )

    init_schemas = BashOperator(
        task_id="init_schemas",
        bash_command=f"cd {PROJET} && {PYTHON} scripts/initialiser_base.py",
    )

    charger_brut = BashOperator(
        task_id="charger_brut",
        bash_command=f"cd {PROJET} && {PYTHON} etl/raw/charger_brut.py",
    )

    dbt_run_sans_agregat = BashOperator(
        task_id="dbt_run_sans_agregat",
        bash_command=(
            f"cd {PROJET}/dbt && dbt run --project-dir . --profiles-dir profiles "
            "--exclude agg_engagement_semaine"
        ),
    )

    charger_fact_engagement = BashOperator(
        task_id="charger_fact_engagement",
        bash_command=f"cd {PROJET} && {PYTHON} etl/facts/charger_fact_engagement.py",
    )

    dbt_run_agregat = BashOperator(
        task_id="dbt_run_agregat",
        bash_command=(
            f"cd {PROJET}/dbt && dbt run --project-dir . --profiles-dir profiles "
            "--select agg_engagement_semaine"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {PROJET}/dbt && dbt test --project-dir . --profiles-dir profiles",
    )

    controles_qualite = BashOperator(
        task_id="controles_qualite",
        bash_command=f"cd {PROJET} && {PYTHON} etl/quality/controles_qualite.py",
    )

    tests_validation = BashOperator(
        task_id="tests_validation",
        bash_command=f"cd {PROJET} && {PYTHON} -m pytest tests/test_validation.py -v",
    )

    (
        profile_sources
        >> convert_to_parquet
        >> init_schemas
        >> charger_brut
        >> dbt_run_sans_agregat
        >> charger_fact_engagement
        >> dbt_run_agregat
        >> dbt_test
        >> controles_qualite
        >> tests_validation
    )
