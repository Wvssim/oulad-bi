-- Etape 6 : dimension evaluation (grain = une evaluation, id_assessment)
DROP TABLE IF EXISTS dwh.dim_evaluation CASCADE;

CREATE TABLE dwh.dim_evaluation AS
SELECT
    id_assessment AS id_evaluation,
    code_module,
    code_presentation,
    assessment_type AS type_evaluation,
    jour_limite,
    ponderation
FROM stg.stg_assessments;

ALTER TABLE dwh.dim_evaluation ADD PRIMARY KEY (id_evaluation);
