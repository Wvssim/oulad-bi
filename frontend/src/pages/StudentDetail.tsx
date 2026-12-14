import { Fragment, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { BadgeResultat, BadgeStatut, PastilleRisque } from "../components/Badges";
import { Chargement, Erreur, Vide } from "../components/Etat";
import InterventionModal from "../components/InterventionModal";
import { useApi } from "../hooks/useApi";
import type { PredictResponse } from "../types";

export default function StudentDetail() {
  const { id } = useParams();
  const idEtudiant = Number(id);
  const [modalOuvert, setModalOuvert] = useState(false);
  const [predictData, setPredictData] = useState<Record<number, PredictResponse>>({});

  const req = useApi(() => api.etudiant(idEtudiant), [idEtudiant]);

  useEffect(() => {
    if (!req.donnees) return;
    req.donnees.inscriptions.forEach((insc) => {
      api.predire(idEtudiant, insc.id_module_presentation).then((res) => {
        setPredictData((prev) => ({ ...prev, [insc.id_module_presentation]: res }));
      }).catch(() => undefined);
    });
  }, [req.donnees, idEtudiant]);

  if (req.chargement) return <Chargement />;
  if (req.erreur) return <Erreur message={req.erreur} />;
  if (!req.donnees) return <Vide />;

  const e = req.donnees;

  return (
    <div>
      <Link to="/etudiants" className="lien-retour">
        ← Retour aux étudiants
      </Link>
      <h2>Étudiant {e.id_etudiant}</h2>
      <p className="sous-titre">
        Genre : {e.genre} · Situation de handicap déclarée : {e.situation_handicap}
      </p>

      <div className="grille-2">
        <div className="carte">
          <h3>Inscriptions</h3>
          {e.inscriptions.length === 0 && <Vide />}
          {e.inscriptions.length > 0 && (
            <div className="tableau-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Module</th>
                    <th>Présentation</th>
                    <th>Résultat</th>
                    <th>Risque</th>
                  </tr>
                </thead>
                <tbody>
                  {e.inscriptions.map((i) => (
                    <Fragment key={i.id_resultat}>
                      <tr>
                        <td>{i.code_module}</td>
                        <td>{i.code_presentation}</td>
                        <td>
                          <BadgeResultat resultat={i.resultat_final} />
                        </td>
                        <td>
                          <PastilleRisque score={i.risk_score} />
                        </td>
                      </tr>
                      {predictData[i.id_module_presentation]?.raisons?.length > 0 && (
                        <tr>
                          <td colSpan={4} style={{ paddingTop: 4, paddingBottom: 8 }}>
                            <div style={{ fontSize: 12, color: "var(--couleur-texte-secondaire, #aaa)" }}>
                              <strong style={{ color: "var(--couleur-texte, inherit)" }}>Facteurs de risque :</strong>
                              <ul style={{ margin: "4px 0 0 16px", padding: 0, lineHeight: 1.6 }}>
                                {predictData[i.id_module_presentation].raisons.map((r, idx) => (
                                  <li key={idx}>{r}</li>
                                ))}
                              </ul>
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <button className="bouton bouton-primaire" style={{ marginTop: 14 }} onClick={() => setModalOuvert(true)}>
            Créer une intervention
          </button>
        </div>

        <div className="carte">
          <h3>Activité hebdomadaire sur la plateforme</h3>
          {e.engagement.length === 0 && <Vide message="Aucune activité enregistrée." />}
          {e.engagement.length > 0 && (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={e.engagement} margin={{ top: 4, right: 12, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e6eb" />
                <XAxis dataKey="semaine" fontSize={12} label={{ value: "Semaine", position: "insideBottom", offset: -2 }} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Line type="monotone" dataKey="total_clics" name="Connexions" stroke="#2f6fed" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="carte">
        <h3>Historique des interventions</h3>
        {e.interventions.length === 0 && <Vide message="Aucune intervention enregistrée." />}
        {e.interventions.length > 0 && (
          <div className="tableau-scroll">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Type</th>
                  <th>Note</th>
                  <th>Statut</th>
                </tr>
              </thead>
              <tbody>
                {e.interventions.map((i) => (
                  <tr key={i.id}>
                    <td>{new Date(i.cree_le).toLocaleDateString("fr-FR")}</td>
                    <td>{i.type}</td>
                    <td>{i.note || "—"}</td>
                    <td>
                      <BadgeStatut statut={i.statut} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalOuvert && (
        <InterventionModal
          idEtudiant={e.id_etudiant}
          idModulePresentation={e.inscriptions[0]?.id_module_presentation ?? null}
          onFerme={() => setModalOuvert(false)}
          onCree={() => {
            setModalOuvert(false);
            req.recharger();
          }}
        />
      )}
    </div>
  );
}
