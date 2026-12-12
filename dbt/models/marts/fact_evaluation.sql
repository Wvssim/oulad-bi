{{ config(
    pre_hook=[
        "{{ drop_constraint_if_exists('dwh', 'fact_evaluation', 'fact_evaluation_pkey') }}",
        "DROP INDEX IF EXISTS dwh.idx_fact_evaluation_etudiant",
    ],
    post_hook=[
        "ALTER TABLE {{ this }} ADD PRIMARY KEY (id_fait_evaluation)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_etudiant) REFERENCES {{ ref('dim_etudiant') }}(id_etudiant)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_evaluation) REFERENCES {{ ref('dim_evaluation') }}(id_evaluation)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_module_presentation) REFERENCES {{ ref('dim_module') }}(id_module_presentation)",
        "CREATE INDEX idx_fact_evaluation_etudiant ON {{ this }}(id_etudiant)",
    ]
) }}

SELECT
    row_number() OVER () AS id_fait_evaluation,
    sa.id_student AS id_etudiant,
    sa.id_assessment AS id_evaluation,
    dm.id_module_presentation,
    sa.jour_soumission,
    sa.score,
    sa.banque_reponse,
    (sa.jour_soumission > de.jour_limite) AS en_retard
FROM {{ ref('stg_student_assessment') }} sa
JOIN {{ ref('dim_evaluation') }} de ON de.id_evaluation = sa.id_assessment
JOIN {{ ref('dim_module') }} dm
    ON dm.code_module = de.code_module AND dm.code_presentation = de.code_presentation
