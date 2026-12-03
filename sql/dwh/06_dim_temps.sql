-- Etape 6 : dimension temps.
-- OULAD exprime les dates en jours relatifs au debut de la presentation
-- (jour 0), potentiellement negatifs. Plage couvrant toutes les valeurs
-- observees dans studentVle, studentAssessment, studentRegistration et
-- assessments (-365 a 608), avec marge.
DROP TABLE IF EXISTS dwh.dim_temps CASCADE;

CREATE TABLE dwh.dim_temps AS
SELECT
    jour AS id_jour,
    jour,
    floor(jour / 7.0)::INTEGER AS semaine,
    (jour < 0) AS avant_debut_presentation
FROM generate_series(-400, 650) AS jour;

ALTER TABLE dwh.dim_temps ADD PRIMARY KEY (id_jour);
