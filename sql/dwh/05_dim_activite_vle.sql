-- Etape 6 : dimension activite VLE (grain = une ressource, id_site)
DROP TABLE IF EXISTS dwh.dim_activite_vle CASCADE;

CREATE TABLE dwh.dim_activite_vle AS
SELECT
    id_site AS id_activite_vle,
    code_module,
    code_presentation,
    activity_type AS type_activite,
    semaine_debut,
    semaine_fin
FROM stg.stg_vle;

ALTER TABLE dwh.dim_activite_vle ADD PRIMARY KEY (id_activite_vle);
