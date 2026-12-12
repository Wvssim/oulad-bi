FROM apache/airflow:3.4.0

# Dependances du pipeline OULAD (etl/*, scripts/*, dbt/*) en plus de ce
# qu'Airflow fournit deja. Isole de .venv (FastAPI, scikit-learn) : image
# dediee a l'orchestration.
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
