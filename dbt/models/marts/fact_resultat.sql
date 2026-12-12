{{ config(
    pre_hook=[
        "{{ drop_constraint_if_exists('dwh', 'fact_resultat', 'fact_resultat_pkey') }}",
        "DROP INDEX IF EXISTS dwh.idx_fact_resultat_module",
        "DROP INDEX IF EXISTS dwh.idx_fact_resultat_etudiant",
    ],
    post_hook=[
        "ALTER TABLE {{ this }} ADD PRIMARY KEY (id_resultat)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_etudiant) REFERENCES {{ ref('dim_etudiant') }}(id_etudiant)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_module_presentation) REFERENCES {{ ref('dim_module') }}(id_module_presentation)",
        "CREATE INDEX idx_fact_resultat_module ON {{ this }}(id_module_presentation)",
        "CREATE INDEX idx_fact_resultat_etudiant ON {{ this }}(id_etudiant)",
    ]
) }}

SELECT
    row_number() OVER () AS id_resultat,
    si.id_student AS id_etudiant,
    dm.id_module_presentation,
    si.region,
    si.highest_education,
    si.imd_band,
    si.age_band,
    si.nb_tentatives_precedentes,
    si.credits_etudies,
    si.final_result AS resultat_final,
    sr.jour_inscription,
    sr.jour_desinscription,
    coalesce(sr.a_abandonne, false) AS a_abandonne
FROM {{ ref('stg_student_info') }} si
JOIN {{ ref('dim_module') }} dm
    ON dm.code_module = si.code_module AND dm.code_presentation = si.code_presentation
LEFT JOIN {{ ref('stg_student_registration') }} sr
    ON sr.code_module = si.code_module
   AND sr.code_presentation = si.code_presentation
   AND sr.id_student = si.id_student
