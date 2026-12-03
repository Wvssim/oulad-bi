-- Etape 7 : fait resultat (grain = une inscription etudiant x module x presentation)
DROP TABLE IF EXISTS dwh.fact_resultat CASCADE;

CREATE TABLE dwh.fact_resultat AS
SELECT
    row_number() OVER () AS id_resultat,
    si.id_student AS id_etudiant,
    dm.id_module_presentation,
    si.region,
    si.highest_education,
    si.imd_band,
    si.age_band,
    si.nb_tentatives_precedentes,
    si.credits_etudies,
    si.final_result AS resultat_final,
    sr.jour_inscription,
    sr.jour_desinscription,
    coalesce(sr.a_abandonne, false) AS a_abandonne
FROM stg.stg_student_info si
JOIN dwh.dim_module dm
    ON dm.code_module = si.code_module AND dm.code_presentation = si.code_presentation
LEFT JOIN stg.stg_student_registration sr
    ON sr.code_module = si.code_module
   AND sr.code_presentation = si.code_presentation
   AND sr.id_student = si.id_student;

ALTER TABLE dwh.fact_resultat ADD PRIMARY KEY (id_resultat);
ALTER TABLE dwh.fact_resultat ADD FOREIGN KEY (id_etudiant) REFERENCES dwh.dim_etudiant(id_etudiant);
ALTER TABLE dwh.fact_resultat ADD FOREIGN KEY (id_module_presentation) REFERENCES dwh.dim_module(id_module_presentation);
CREATE INDEX idx_fact_resultat_module ON dwh.fact_resultat(id_module_presentation);
CREATE INDEX idx_fact_resultat_etudiant ON dwh.fact_resultat(id_etudiant);
