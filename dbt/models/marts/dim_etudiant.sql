{{ config(
    pre_hook=["{{ drop_constraint_if_exists('dwh', 'dim_etudiant', 'dim_etudiant_pkey') }}"],
    post_hook=["ALTER TABLE {{ this }} ADD PRIMARY KEY (id_etudiant)"]
) }}

SELECT DISTINCT
    id_student AS id_etudiant,
    gender AS genre,
    disability AS situation_handicap
FROM {{ ref('stg_student_info') }}
