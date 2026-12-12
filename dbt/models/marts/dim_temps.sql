{{ config(
    pre_hook=["{{ drop_constraint_if_exists('dwh', 'dim_temps', 'dim_temps_pkey') }}"],
    post_hook=["ALTER TABLE {{ this }} ADD PRIMARY KEY (id_jour)"]
) }}

SELECT
    jour AS id_jour,
    jour,
    floor(jour / 7.0)::INTEGER AS semaine,
    (jour < 0) AS avant_debut_presentation
FROM generate_series(-400, 650) AS jour
