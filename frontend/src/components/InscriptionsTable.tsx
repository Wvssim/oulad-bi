import { Link } from "react-router-dom";
import type { Inscription } from "../types";
import { BadgeResultat, PastilleRisque } from "./Badges";

interface Props {
  items: Inscription[];
  afficherActionIntervention?: boolean;
  onCreerIntervention?: (inscription: Inscription) => void;
}

export default function InscriptionsTable({
  items,
  afficherActionIntervention = false,
  onCreerIntervention,
}: Props) {
  return (
    <div className="tableau-scroll">
      <table>
        <thead>
          <tr>
            <th>Étudiant</th>
            <th>Module</th>
            <th>Présentation</th>
            <th>Genre</th>
            <th>Résultat</th>
            <th>Tentatives préc.</th>
            <th>Risque</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.id_resultat}>
              <td>
                <Link to={`/etudiants/${i.id_etudiant}`}>{i.id_etudiant}</Link>
              </td>
              <td>{i.code_module}</td>
              <td>{i.code_presentation}</td>
              <td>{i.genre}</td>
              <td>
                <BadgeResultat resultat={i.resultat_final} />
              </td>
              <td>{i.nb_tentatives_precedentes}</td>
              <td>
                <PastilleRisque score={i.risk_score} />
              </td>
              <td>
                {afficherActionIntervention && (
                  <button className="bouton bouton-primaire" onClick={() => onCreerIntervention?.(i)}>
                    Créer une intervention
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
