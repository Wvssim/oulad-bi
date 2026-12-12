SELECT DISTINCT
    CAST(id_site AS BIGINT) AS id_site,
    code_module,
    code_presentation,
    activity_type,
    {{ safe_cast_integer('week_from') }} AS semaine_debut,
    {{ safe_cast_integer('week_to') }} AS semaine_fin
FROM {{ source('raw', 'raw_vle') }}
