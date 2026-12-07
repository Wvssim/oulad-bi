-- Etape 7 + 9 : fait engagement (grain = clics d'un etudiant sur une
-- ressource VLE, un jour donne), partitionne par intervalle de jours
-- (etape 9 : optimisation). 10,7 M lignes reparties en 4 partitions,
-- ce qui permet a PostgreSQL d'elaguer (partition pruning) les
-- partitions non concernees par une requete filtrant sur id_jour
-- (ex: dashboards "debut de presentation" vs "fin de presentation").
DROP TABLE IF EXISTS dwh.fact_engagement CASCADE;

CREATE TABLE dwh.fact_engagement (
    id_fait_engagement BIGINT NOT NULL,
    id_etudiant BIGINT NOT NULL,
    id_module_presentation INTEGER NOT NULL,
    id_activite_vle BIGINT NOT NULL,
    id_jour INTEGER NOT NULL,
    clics INTEGER,
    PRIMARY KEY (id_jour, id_fait_engagement)
) PARTITION BY RANGE (id_jour);

CREATE TABLE dwh.fact_engagement_avant_debut
    PARTITION OF dwh.fact_engagement FOR VALUES FROM (MINVALUE) TO (0);
CREATE TABLE dwh.fact_engagement_debut
    PARTITION OF dwh.fact_engagement FOR VALUES FROM (0) TO (90);
CREATE TABLE dwh.fact_engagement_milieu
    PARTITION OF dwh.fact_engagement FOR VALUES FROM (90) TO (180);
CREATE TABLE dwh.fact_engagement_fin
    PARTITION OF dwh.fact_engagement FOR VALUES FROM (180) TO (MAXVALUE);

INSERT INTO dwh.fact_engagement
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

ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_etudiant) REFERENCES dwh.dim_etudiant(id_etudiant);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_module_presentation) REFERENCES dwh.dim_module(id_module_presentation);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_activite_vle) REFERENCES dwh.dim_activite_vle(id_activite_vle);
ALTER TABLE dwh.fact_engagement ADD FOREIGN KEY (id_jour) REFERENCES dwh.dim_temps(id_jour);
CREATE INDEX idx_fact_engagement_module ON dwh.fact_engagement(id_module_presentation);
CREATE INDEX idx_fact_engagement_etudiant ON dwh.fact_engagement(id_etudiant);
