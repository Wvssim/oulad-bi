SELECT DISTINCT
    code_module,
    code_presentation,
    CAST(module_presentation_length AS INTEGER) AS longueur_presentation_jours
FROM {{ source('raw', 'raw_courses') }}
