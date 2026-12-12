WITH numerotes AS (
    SELECT
        CAST(id_assessment AS BIGINT) AS id_assessment,
        code_module,
        code_presentation,
        assessment_type,
        {{ safe_cast_integer('date') }} AS jour_limite,
        CAST(weight AS DOUBLE PRECISION) AS ponderation,
        row_number() OVER (PARTITION BY id_assessment ORDER BY id_assessment) AS rang
    FROM {{ source('raw', 'raw_assessments') }}
)
SELECT id_assessment, code_module, code_presentation, assessment_type, jour_limite, ponderation
FROM numerotes
WHERE rang = 1
