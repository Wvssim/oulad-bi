{{ config(
    pre_hook=["{{ drop_constraint_if_exists('dwh', 'dim_activite_vle', 'dim_activite_vle_pkey') }}"],
    post_hook=["ALTER TABLE {{ this }} ADD PRIMARY KEY (id_activite_vle)"]
) }}

SELECT
    id_site AS id_activite_vle,
    code_module,
    code_presentation,
    activity_type AS type_activite,
    semaine_debut,
    semaine_fin
FROM {{ ref('stg_vle') }}
