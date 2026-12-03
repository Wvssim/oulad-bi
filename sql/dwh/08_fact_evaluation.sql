-- Etape 7 : fait evaluation (grain = une soumission d'evaluation par un etudiant)
DROP TABLE IF EXISTS dwh.fact_evaluation CASCADE;

CREATE TABLE dwh.fact_evaluation AS
SELECT
    row_number() OVER () AS id_fait_evaluation,
    sa.id_student AS id_etudiant,
    sa.id_assessment AS id_evaluation,
    dm.id_module_presentation,
    sa.jour_soumission,
    sa.score,
    sa.banque_reponse,
    (sa.jour_soumission > de.jour_limite) AS en_retard
FROM stg.stg_student_assessment sa
JOIN dwh.dim_evaluation de ON de.id_evaluation = sa.id_assessment
JOIN dwh.dim_module dm
    ON dm.code_module = de.code_module AND dm.code_presentation = de.code_presentation;

ALTER TABLE dwh.fact_evaluation ADD PRIMARY KEY (id_fait_evaluation);
ALTER TABLE dwh.fact_evaluation ADD FOREIGN KEY (id_etudiant) REFERENCES dwh.dim_etudiant(id_etudiant);
ALTER TABLE dwh.fact_evaluation ADD FOREIGN KEY (id_evaluation) REFERENCES dwh.dim_evaluation(id_evaluation);
ALTER TABLE dwh.fact_evaluation ADD FOREIGN KEY (id_module_presentation) REFERENCES dwh.dim_module(id_module_presentation);
CREATE INDEX idx_fact_evaluation_etudiant ON dwh.fact_evaluation(id_etudiant);
