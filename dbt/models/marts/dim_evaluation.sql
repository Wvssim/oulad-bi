{{ config(
    pre_hook=["{{ drop_constraint_if_exists('dwh', 'dim_evaluation', 'dim_evaluation_pkey') }}"],
    post_hook=["ALTER TABLE {{ this }} ADD PRIMARY KEY (id_evaluation)"]
) }}

SELECT
    id_assessment AS id_evaluation,
    code_module,
    code_presentation,
    assessment_type AS type_evaluation,
    jour_limite,
    ponderation
FROM {{ ref('stg_assessments') }}
