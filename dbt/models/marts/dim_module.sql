{{ config(
    pre_hook=[
        "{{ drop_constraint_if_exists('dwh', 'dim_module', 'dim_module_pkey') }}",
        "{{ drop_constraint_if_exists('dwh', 'dim_module', 'uq_dim_module') }}",
    ],
    post_hook=[
        "ALTER TABLE {{ this }} ADD PRIMARY KEY (id_module_presentation)",
        "ALTER TABLE {{ this }} ADD CONSTRAINT uq_dim_module UNIQUE (code_module, code_presentation)",
    ]
) }}

SELECT
    row_number() OVER (ORDER BY code_module, code_presentation) AS id_module_presentation,
    code_module,
    code_presentation,
    longueur_presentation_jours,
    CAST(substring(code_presentation, 1, 4) AS INTEGER) AS annee,
    substring(code_presentation, 5, 1) AS periode,
    CASE substring(code_presentation, 5, 1)
        WHEN 'B' THEN 'Fevrier'
        WHEN 'J' THEN 'Octobre'
    END AS mois_debut
FROM {{ ref('stg_courses') }}
