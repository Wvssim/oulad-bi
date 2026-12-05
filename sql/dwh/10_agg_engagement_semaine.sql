-- Etape 8 : agregat hebdomadaire d'engagement.
-- Pre-calcule les clics par etudiant x module-presentation x semaine, pour
-- accelerer les tableaux de bord Power BI (evite de scanner fact_engagement,
-- 10,7 M lignes, a chaque ouverture d'un visuel).
DROP TABLE IF EXISTS dwh.agg_engagement_semaine CASCADE;

CREATE TABLE dwh.agg_engagement_semaine AS
SELECT
    fe.id_etudiant,
    fe.id_module_presentation,
    dt.semaine,
    count(*) AS nb_evenements,
    sum(fe.clics) AS total_clics,
    count(DISTINCT fe.id_activite_vle) AS nb_ressources_distinctes
FROM dwh.fact_engagement fe
JOIN dwh.dim_temps dt ON dt.id_jour = fe.id_jour
GROUP BY fe.id_etudiant, fe.id_module_presentation, dt.semaine;

ALTER TABLE dwh.agg_engagement_semaine
    ADD PRIMARY KEY (id_etudiant, id_module_presentation, semaine);
ALTER TABLE dwh.agg_engagement_semaine
    ADD FOREIGN KEY (id_etudiant) REFERENCES dwh.dim_etudiant(id_etudiant);
ALTER TABLE dwh.agg_engagement_semaine
    ADD FOREIGN KEY (id_module_presentation) REFERENCES dwh.dim_module(id_module_presentation);
CREATE INDEX idx_agg_engagement_module ON dwh.agg_engagement_semaine(id_module_presentation);
