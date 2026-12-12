{{ config(
    pre_hook=[
        "{{ drop_constraint_if_exists('dwh', 'agg_engagement_semaine', 'agg_engagement_semaine_pkey') }}",
        "DROP INDEX IF EXISTS dwh.idx_agg_engagement_module",
    ],
    post_hook=[
        "ALTER TABLE {{ this }} ADD PRIMARY KEY (id_etudiant, id_module_presentation, semaine)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_etudiant) REFERENCES {{ ref('dim_etudiant') }}(id_etudiant)",
        "ALTER TABLE {{ this }} ADD FOREIGN KEY (id_module_presentation) REFERENCES {{ ref('dim_module') }}(id_module_presentation)",
        "CREATE INDEX idx_agg_engagement_module ON {{ this }}(id_module_presentation)",
    ]
) }}

SELECT
    fe.id_etudiant,
    fe.id_module_presentation,
    dt.semaine,
    count(*) AS nb_evenements,
    sum(fe.clics) AS total_clics,
    count(DISTINCT fe.id_activite_vle) AS nb_ressources_distinctes
FROM {{ source('dwh_externe', 'fact_engagement') }} fe
JOIN {{ ref('dim_temps') }} dt ON dt.id_jour = fe.id_jour
GROUP BY fe.id_etudiant, fe.id_module_presentation, dt.semaine
