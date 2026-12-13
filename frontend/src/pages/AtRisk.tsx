import { useState } from "react";
import { api } from "../api/client";
import { Chargement, Erreur, Vide } from "../components/Etat";
import InscriptionsTable from "../components/InscriptionsTable";
import InterventionModal from "../components/InterventionModal";
import { useApi } from "../hooks/useApi";
import type { Inscription } from "../types";

const TAILLE_PAGE = 50;

function exporterCSV(items: Inscription[], seuil: number): void {
  const entetes: (keyof Inscription)[] = [
    "id_etudiant", "id_module_presentation", "code_module", "code_presentation",
    "annee", "genre", "resultat_final", "risk_score", "credits_etudies",
  ];
  const lignes = items.map((i) =>
    entetes.map((h) => String(i[h] ?? "")).join(";")
  );
  const contenu = [entetes.join(";"), ...lignes].join("\n");
  const blob = new Blob(["﻿" + contenu], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const lien = document.createElement("a");
  lien.href = url;
  lien.download = `etudiants_a_risque_seuil${Math.round(seuil * 100)}.csv`;
  lien.click();
  URL.revokeObjectURL(url);
}

export default function AtRisk() {
  const [page, setPage] = useState(1);
  const [seuil, setSeuil] = useState(0.7);
  const [seuilSaisi, setSeuilSaisi] = useState("70");
  const [capacite, setCapacite] = useState("");
  const [selection, setSelection] = useState<Inscription | null>(null);

  const req = useApi(
    () => api.etudiants({ page, taille_page: TAILLE_PAGE, risque_min: seuil, tri: "-risque" }),
    [page, seuil]
  );

  const totalPages = req.donnees ? Math.max(1, Math.ceil(req.donnees.total / TAILLE_PAGE)) : 1;
  const nCapacite = capacite ? Math.max(1, parseInt(capacite, 10)) : null;

  function appliquerSeuil() {
    const v = parseFloat(seuilSaisi) / 100;
    if (!isNaN(v) && v >= 0 && v <= 1) {
      setSeuil(v);
      setPage(1);
    }
  }

  return (
    <div>
      <h2>Étudiants à risque</h2>

      <div className="barre-filtres" style={{ flexWrap: "wrap", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <label htmlFor="seuil-input" style={{ fontWeight: 500 }}>
            Seuil de risque (%) :
          </label>
          <input
            id="seuil-input"
            type="number"
            min={0}
            max={100}
            step={5}
            value={seuilSaisi}
            onChange={(e) => setSeuilSaisi(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && appliquerSeuil()}
            style={{ width: 70 }}
            aria-label="Seuil de risque en pourcentage"
          />
          <button className="bouton bouton-secondaire" onClick={appliquerSeuil}>
            Appliquer
          </button>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <label htmlFor="capacite-input" style={{ fontWeight: 500 }}>
            Capacité (étudiants/semaine) :
          </label>
          <input
            id="capacite-input"
            type="number"
            min={1}
            placeholder="ex : 20"
            value={capacite}
            onChange={(e) => setCapacite(e.target.value)}
            style={{ width: 90 }}
            aria-label="Capacité de suivi hebdomadaire"
          />
        </div>

        {req.donnees && req.donnees.items.length > 0 && (
          <button
            className="bouton bouton-secondaire"
            onClick={() => exporterCSV(req.donnees!.items, seuil)}
            aria-label="Exporter la liste en CSV"
          >
            Exporter CSV
          </button>
        )}
      </div>

      {nCapacite !== null && req.donnees && (
        <div className="boite-info" style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <span>
            <strong>{req.donnees.total.toLocaleString("fr-FR")}</strong> inscriptions ≥ {Math.round(seuil * 100)} %
          </span>
          <span style={{ color: "var(--texte-att)", fontSize: 13 }}>·</span>
          <span>
            {req.donnees.total > nCapacite ? (
              <><strong>{Math.ceil(req.donnees.total / nCapacite)} sem.</strong> à {nCapacite}/sem.</>
            ) : (
              <>Traitable en <strong>1 semaine</strong> ({nCapacite}/sem.)</>
            )}
          </span>
        </div>
      )}

      {req.chargement && <Chargement />}
      {req.erreur && <Erreur message={req.erreur} />}
      {req.donnees && req.donnees.items.length === 0 && (
        <Vide message={`Aucune inscription au-dessus du seuil de ${Math.round(seuil * 100)} %.`} />
      )}
      {req.donnees && req.donnees.items.length > 0 && (
        <>
          <InscriptionsTable
            items={req.donnees.items}
            afficherActionIntervention
            onCreerIntervention={setSelection}
          />
          <div className="pagination">
            <button
              className="bouton bouton-secondaire"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Précédent
            </button>
            <span>
              Page {page} / {totalPages}
            </span>
            <button
              className="bouton bouton-secondaire"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        </>
      )}

      {selection && (
        <InterventionModal
          idEtudiant={selection.id_etudiant}
          idModulePresentation={selection.id_module_presentation}
          onFerme={() => setSelection(null)}
          onCree={() => setSelection(null)}
        />
      )}
    </div>
  );
}
