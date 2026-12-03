-- Etape 6 : dimension module (grain = une presentation d'un module)
DROP TABLE IF EXISTS dwh.dim_module CASCADE;

CREATE TABLE dwh.dim_module AS
SELECT
    row_number() OVER (ORDER BY code_module, code_presentation) AS id_module_presentation,
    code_module,
    code_presentation,
    longueur_presentation_jours,
    CAST(substring(code_presentation, 1, 4) AS INTEGER) AS annee,
    substring(code_presentation, 5, 1) AS periode,
    CASE substring(code_presentation, 5, 1)
        WHEN 'B' THEN 'Fevrier'
        WHEN 'J' THEN 'Octobre'
    END AS mois_debut
FROM stg.stg_courses;

ALTER TABLE dwh.dim_module ADD PRIMARY KEY (id_module_presentation);
ALTER TABLE dwh.dim_module ADD CONSTRAINT uq_dim_module UNIQUE (code_module, code_presentation);
