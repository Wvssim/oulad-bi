WITH numerotes AS (
    SELECT
        CAST(id_assessment AS BIGINT) AS id_assessment,
        CAST(id_student AS BIGINT) AS id_student,
        CAST(date_submitted AS INTEGER) AS jour_soumission,
        (is_banked = 1) AS banque_reponse,
        {{ safe_cast_double('score') }} AS score,
        row_number() OVER (
            PARTITION BY id_assessment, id_student ORDER BY id_student
        ) AS rang
    FROM {{ source('raw', 'raw_student_assessment') }}
)
SELECT id_assessment, id_student, jour_soumission, banque_reponse, score
FROM numerotes
WHERE rang = 1
