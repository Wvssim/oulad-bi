import { useState } from "react";
import { api, ApiError } from "../api/client";
import { BadgeStatut } from "../components/Badges";
import { Chargement, Erreur, Vide } from "../components/Etat";
import InterventionModal from "../components/InterventionModal";
import { useApi } from "../hooks/useApi";
import type { Intervention } from "../types";

const LIBELLES_RESULTAT: Record<string, string> = {
  joint: "Joint",
  non_joint: "Non joint",
  amelioration_constatee: "Amélioration constatée",
  sans_suite: "Sans suite",
  non_renseigne: "—",
};

function BadgeResultat({ resultat }: { resultat: string | null }) {
  const val = resultat ?? "non_renseigne";
  const couleur: Record<string, string> = {
    joint: "#0d9488",
    amelioration_constatee: "#3b82f6",
    non_joint: "#f97316",
    sans_suite: "#6b7280",
    non_renseigne: "#52525b",
  };
  return (
    <span
      style={{
        background: couleur[val] ?? "#ccc",
        color: "#fff",
        borderRadius: 4,
        padding: "2px 8px",
        fontSize: "0.82em",
      }}
    >
      {LIBELLES_RESULTAT[val] ?? val}
    </span>
  );
}

export default function Interventions() {
  const [filtreEtudiant, setFiltreEtudiant] = useState("");
  const [enEdition, setEnEdition] = useState<Intervention | null>(null);
  const [modalCreationOuvert, setModalCreationOuvert] = useState(false);
  const [erreurSuppression, setErreurSuppression] = useState<string | null>(null);

  const req = useApi(
    () => api.interventions(filtreEtudiant ? Number(filtreEtudiant) : undefined),
    [filtreEtudiant]
  );

  const synthese = useApi(() => api.syntheseInterventions(), []);

  async function supprimer(id: number) {
    setErreurSuppression(null);
    try {
      await api.supprimerIntervention(id);
      req.recharger();
      synthese.recharger();
    } catch (err) {
      setErreurSuppression(err instanceof ApiError ? err.message : "Erreur inattendue.");
    }
  }

  return (
    <div>
      <h2>Interventions</h2>

      {/* Synthèse globale */}
      {synthese.donnees && (
        <div
          className="carte"
          style={{
            display: "flex",
            gap: 16,
            flexWrap: "wrap",
            marginBottom: 20,
            padding: "12px 16px",
          }}
        >
          <div>
            <div style={{ fontSize: "1.5em", fontWeight: 700 }}>{synthese.donnees.total}</div>
            <div style={{ fontSize: "0.85em", color: "var(--texte-att)" }}>Total</div>
          </div>
          {Object.entries(synthese.donnees.par_statut).map(([statut, n]) => (
            <div key={statut}>
              <div style={{ fontSize: "1.5em", fontWeight: 700 }}>{n}</div>
              <div style={{ fontSize: "0.85em", color: "var(--texte-att)" }}>
                {statut === "ouverte" ? "Ouvertes" : statut === "en_cours" ? "En cours" : "Clôturées"}
              </div>
            </div>
          ))}
          <div style={{ borderLeft: "1px solid var(--bordure)", paddingLeft: 16, marginLeft: 4 }}>
            <div style={{ fontSize: "0.85em", fontWeight: 600, marginBottom: 4 }}>Résultats de suivi</div>
            {Object.entries(synthese.donnees.par_resultat_suivi).map(([r, n]) => (
              <div key={r} style={{ fontSize: "0.82em", color: "var(--texte-att)" }}>
                {LIBELLES_RESULTAT[r] ?? r} : {n}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="barre-filtres">
        <input
          type="number"
          placeholder="Filtrer par id étudiant"
          value={filtreEtudiant}
          onChange={(e) => setFiltreEtudiant(e.target.value)}
          style={{ width: 200 }}
          aria-label="Filtrer par identifiant étudiant"
        />
        <button className="bouton bouton-primaire" onClick={() => setModalCreationOuvert(true)}>
          + Nouvelle intervention
        </button>
      </div>

      {erreurSuppression && <Erreur message={erreurSuppression} />}
      {req.chargement && <Chargement />}
      {req.erreur && <Erreur message={req.erreur} />}
      {req.donnees && req.donnees.length === 0 && <Vide message="Aucune intervention enregistrée." />}
      {req.donnees && req.donnees.length > 0 && (
        <div className="tableau-scroll">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Étudiant</th>
                <th>Type</th>
                <th>Note</th>
                <th>Statut</th>
                <th>Résultat</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {req.donnees.map((i) => (
                <tr key={i.id}>
                  <td>{new Date(i.cree_le).toLocaleDateString("fr-FR")}</td>
                  <td>{i.id_etudiant}</td>
                  <td>{i.type}</td>
                  <td>{i.note || "—"}</td>
                  <td>
                    <BadgeStatut statut={i.statut} />
                  </td>
                  <td>
                    <BadgeResultat resultat={i.resultat_suivi} />
                  </td>
                  <td style={{ display: "flex", gap: 8 }}>
                    <button className="bouton bouton-secondaire" onClick={() => setEnEdition(i)}>
                      Modifier
                    </button>
                    <button className="bouton bouton-danger" onClick={() => supprimer(i.id)}>
                      Supprimer
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {modalCreationOuvert && (
        <InterventionModal
          onFerme={() => setModalCreationOuvert(false)}
          onCree={() => {
            setModalCreationOuvert(false);
            req.recharger();
            synthese.recharger();
          }}
        />
      )}

      {enEdition && (
        <InterventionModal
          idEtudiant={enEdition.id_etudiant}
          intervention={enEdition}
          onFerme={() => setEnEdition(null)}
          onCree={() => {
            setEnEdition(null);
            req.recharger();
            synthese.recharger();
          }}
        />
      )}
    </div>
  );
}
