WITH numerotes AS (
    SELECT
        code_module,
        code_presentation,
        CAST(id_student AS BIGINT) AS id_student,
        {{ safe_cast_integer('date_registration') }} AS jour_inscription,
        {{ safe_cast_integer('date_unregistration') }} AS jour_desinscription,
        {{ safe_cast_integer('date_unregistration') }} IS NOT NULL AS a_abandonne,
        row_number() OVER (
            PARTITION BY code_module, code_presentation, id_student
            ORDER BY id_student
        ) AS rang
    FROM {{ source('raw', 'raw_student_registration') }}
)
SELECT
    code_module, code_presentation, id_student, jour_inscription,
    jour_desinscription, a_abandonne
FROM numerotes
WHERE rang = 1
