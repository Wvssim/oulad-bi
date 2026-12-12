WITH numerotes AS (
    SELECT
        code_module,
        code_presentation,
        CAST(id_student AS BIGINT) AS id_student,
        gender,
        region,
        highest_education,
        NULLIF(imd_band, '') AS imd_band,
        age_band,
        CAST(num_of_prev_attempts AS INTEGER) AS nb_tentatives_precedentes,
        CAST(studied_credits AS INTEGER) AS credits_etudies,
        disability,
        final_result,
        code_module || '_' || code_presentation AS id_presentation,
        row_number() OVER (
            PARTITION BY code_module, code_presentation, id_student
            ORDER BY id_student
        ) AS rang
    FROM {{ source('raw', 'raw_student_info') }}
)
SELECT
    code_module, code_presentation, id_student, gender, region, highest_education,
    imd_band, age_band, nb_tentatives_precedentes, credits_etudies, disability,
    final_result, id_presentation
FROM numerotes
WHERE rang = 1
