import { useMemo, useState } from "react";
import { api } from "../api/client";
import { Chargement, Erreur, Vide } from "../components/Etat";
import InscriptionsTable from "../components/InscriptionsTable";
import { useApi } from "../hooks/useApi";

const TAILLE_PAGE = 25;

export default function Students() {
  const [page, setPage] = useState(1);
  const [codeModule, setCodeModule] = useState("");
  const [resultat, setResultat] = useState("");
  const [risqueMin, setRisqueMin] = useState("");
  const [tri, setTri] = useState("-risque");

  const modulesReq = useApi(() => api.modules(), []);
  const codesModule = useMemo(() => {
    const vals = new Set((modulesReq.donnees ?? []).map((m) => m.code_module));
    return Array.from(vals).sort();
  }, [modulesReq.donnees]);

  const etudiantsReq = useApi(
    () =>
      api.etudiants({
        page,
        taille_page: TAILLE_PAGE,
        code_module: codeModule || undefined,
        resultat_final: resultat || undefined,
        risque_min: risqueMin ? Number(risqueMin) : undefined,
        tri,
      }),
    [page, codeModule, resultat, risqueMin, tri]
  );

  function majFiltre(fn: () => void) {
    fn();
    setPage(1);
  }

  const totalPages = etudiantsReq.donnees ? Math.max(1, Math.ceil(etudiantsReq.donnees.total / TAILLE_PAGE)) : 1;

  return (
    <div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 12, marginBottom: 20 }}>
        <h2 style={{ margin: 0 }}>Étudiants</h2>
        {etudiantsReq.donnees && (
          <span style={{ fontSize: 13, color: "var(--texte-att)", background: "var(--surface)", border: "1px solid var(--bordure)", borderRadius: 6, padding: "2px 10px" }}>
            {etudiantsReq.donnees.total.toLocaleString("fr-FR")} inscriptions
          </span>
        )}
      </div>

      <div className="barre-filtres">
        <select value={codeModule} onChange={(e) => majFiltre(() => setCodeModule(e.target.value))}>
          <option value="">Tous les modules</option>
          {codesModule.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <select value={resultat} onChange={(e) => majFiltre(() => setResultat(e.target.value))}>
          <option value="">Tous les résultats</option>
          <option value="Pass">Réussite</option>
          <option value="Distinction">Distinction</option>
          <option value="Fail">Échec</option>
          <option value="Withdrawn">Abandon</option>
        </select>
        <input
          type="number"
          min={0}
          max={1}
          step={0.1}
          placeholder="Score risque min (ex : 0.6)"
          value={risqueMin}
          onChange={(e) => majFiltre(() => setRisqueMin(e.target.value))}
          style={{ width: 190 }}
        />
        <select value={tri} onChange={(e) => setTri(e.target.value)}>
          <option value="-risque">Risque décroissant</option>
          <option value="risque">Risque croissant</option>
        </select>
      </div>

      {etudiantsReq.chargement && <Chargement />}
      {etudiantsReq.erreur && <Erreur message={etudiantsReq.erreur} />}
      {etudiantsReq.donnees && etudiantsReq.donnees.items.length === 0 && <Vide />}
      {etudiantsReq.donnees && etudiantsReq.donnees.items.length > 0 && (
        <>
          <InscriptionsTable items={etudiantsReq.donnees.items} />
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
    </div>
  );
}
