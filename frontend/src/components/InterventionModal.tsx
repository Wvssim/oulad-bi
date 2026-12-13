import { useState } from "react";
import { api, ApiError } from "../api/client";
import { Erreur } from "./Etat";
import type { Intervention, ResultatSuivi, StatutIntervention } from "../types";

const TYPES = [
  { valeur: "appel", libelle: "Appel téléphonique" },
  { valeur: "email", libelle: "Email" },
  { valeur: "rendez_vous", libelle: "Rendez-vous" },
  { valeur: "signalement", libelle: "Signalement" },
  { valeur: "autre", libelle: "Autre" },
];

const RESULTATS_SUIVI = [
  { valeur: "", libelle: "— Non renseigné —" },
  { valeur: "joint", libelle: "Joint" },
  { valeur: "non_joint", libelle: "Non joint" },
  { valeur: "amelioration_constatee", libelle: "Amélioration constatée" },
  { valeur: "sans_suite", libelle: "Sans suite" },
];

interface Props {
  idEtudiant?: number;
  idModulePresentation?: number | null;
  intervention?: Intervention;
  onFerme: () => void;
  onCree: () => void;
}

export default function InterventionModal({
  idEtudiant,
  idModulePresentation,
  intervention,
  onFerme,
  onCree,
}: Props) {
  const [idSaisi, setIdSaisi] = useState(idEtudiant !== undefined ? String(idEtudiant) : "");
  const [type, setType] = useState(intervention?.type ?? "appel");
  const [note, setNote] = useState(intervention?.note ?? "");
  const [statut, setStatut] = useState<StatutIntervention>(intervention?.statut ?? "ouverte");
  const [resultatSuivi, setResultatSuivi] = useState<string>(intervention?.resultat_suivi ?? "");
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);

  const idEffectif = idEtudiant ?? Number(idSaisi);

  async function soumettre(e: React.FormEvent) {
    e.preventDefault();
    if (!idEffectif || isNaN(idEffectif)) {
      setErreur("Identifiant étudiant requis.");
      return;
    }
    setEnvoi(true);
    setErreur(null);
    const rSuivi = resultatSuivi === "" ? null : (resultatSuivi as ResultatSuivi);
    try {
      if (intervention) {
        await api.majIntervention(intervention.id, { type, note, statut, resultat_suivi: rSuivi });
      } else {
        await api.creerIntervention({
          id_etudiant: idEffectif,
          id_module_presentation: idModulePresentation ?? null,
          type,
          note,
          statut,
          resultat_suivi: rSuivi,
        });
      }
      onCree();
    } catch (err) {
      setErreur(err instanceof ApiError ? err.message : "Erreur inattendue.");
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <div className="fond-modal" onClick={onFerme}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>
          {intervention ? "Modifier" : "Nouvelle"} intervention
          {idEtudiant !== undefined && <span style={{ color: "var(--texte-att)", fontWeight: 400 }}> — étudiant {idEtudiant}</span>}
        </h3>
        <form onSubmit={soumettre}>
          {idEtudiant === undefined && (
            <div className="champ">
              <label>ID Étudiant</label>
              <input
                type="number"
                placeholder="ex : 12345"
                value={idSaisi}
                onChange={(e) => setIdSaisi(e.target.value)}
                required
                min={1}
              />
            </div>
          )}
          <div className="champ">
            <label>Type</label>
            <select value={type} onChange={(e) => setType(e.target.value)}>
              {TYPES.map((t) => (
                <option key={t.valeur} value={t.valeur}>
                  {t.libelle}
                </option>
              ))}
            </select>
          </div>
          <div className="champ">
            <label>Note</label>
            <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} />
          </div>
          <div className="champ">
            <label>Statut</label>
            <select value={statut} onChange={(e) => setStatut(e.target.value as StatutIntervention)}>
              <option value="ouverte">Ouverte</option>
              <option value="en_cours">En cours</option>
              <option value="cloturee">Clôturée</option>
            </select>
          </div>
          <div className="champ">
            <label>Résultat du suivi</label>
            <select value={resultatSuivi} onChange={(e) => setResultatSuivi(e.target.value)}>
              {RESULTATS_SUIVI.map((r) => (
                <option key={r.valeur} value={r.valeur}>
                  {r.libelle}
                </option>
              ))}
            </select>
          </div>
          {erreur && <Erreur message={erreur} />}
          <div className="modal-actions">
            <button type="button" className="bouton bouton-secondaire" onClick={onFerme}>
              Annuler
            </button>
            <button type="submit" className="bouton bouton-primaire" disabled={envoi}>
              {envoi ? "Enregistrement…" : intervention ? "Enregistrer" : "Créer"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
