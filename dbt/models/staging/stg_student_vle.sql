SELECT
    code_module,
    code_presentation,
    CAST(id_student AS BIGINT) AS id_student,
    CAST(id_site AS BIGINT) AS id_site,
    CAST(date AS INTEGER) AS jour,
    CAST(sum_click AS INTEGER) AS clics
FROM {{ source('raw', 'raw_student_vle') }}
