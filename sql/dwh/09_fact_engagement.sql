-- Etape 7 : fait engagement (grain = clics d'un etudiant sur une ressource VLE, un jour donne)
-- Table la plus volumineuse (10,7 M lignes) : aucun chargement Python
-- intermediaire, tout se fait en SQL cote PostgreSQL a partir de stg.
DROP TABLE IF EXISTS dwh.fact_engagement CASCADE;

CREATE TABLE dwh.fact_engagement AS
SELECT
    row_number() OVER () AS id_fait_engagement,
    sv.id_student AS id_etudiant,
    dm.id_module_presentation,
    sv.id_site AS id_activite_vle,
    sv.jour AS id_jour,
    sv.clics
FROM stg.stg_student_vle sv
JOIN dwh.dim_module dm
    ON dm.code_module = sv.code_module AND dm.code_presentation = sv.code_presentation;

ALTER TABLE dwh.fact_engagement ADD PRIMARY KEY (id_fait_engagement);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_etudiant) REFERENCES dwh.dim_etudiant(id_etudiant);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_module_presentation) REFERENCES dwh.dim_module(id_module_presentation);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_activite_vle) REFERENCES dwh.dim_activite_vle(id_activite_vle);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_jour) REFERENCES dwh.dim_temps(id_jour);
CREATE INDEX idx_fact_engagement_module ON dwh.fact_engagement(id_module_presentation);
CREATE INDEX idx_fact_engagement_jour ON dwh.fact_engagement(id_jour);
