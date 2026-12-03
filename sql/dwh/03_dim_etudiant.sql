-- Etape 6 : dimension etudiant.
-- Grain = un etudiant (id_student). Seuls le genre et le handicap declare
-- sont strictement stables sur toutes les inscriptions d'un etudiant
-- (verifie : 0 variation sur 28 785 etudiants). region/imd_band/age_band/
-- highest_education varient pour 72 etudiants selon l'inscription : ce sont
-- des attributs contextuels a l'inscription, places dans fact_resultat.
DROP TABLE IF EXISTS dwh.dim_etudiant CASCADE;

CREATE TABLE dwh.dim_etudiant AS
SELECT DISTINCT
    id_student AS id_etudiant,
    gender AS genre,
    disability AS situation_handicap
FROM stg.stg_student_info;

ALTER TABLE dwh.dim_etudiant ADD PRIMARY KEY (id_etudiant);
