import { useRef, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TAILLE_MAX_MO = 5;

type ResultatItem = {
  rang: number;
  id_etudiant: number;
  id_module_presentation: number | null;
  code_module: string;
  code_presentation: string;
  risk_score: number;
  source: string;
  raisons: string[];
};

function PastilleRisque({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  let couleur = "#22c55e";
  if (score >= 0.7) couleur = "#ef4444";
  else if (score >= 0.5) couleur = "#f59e0b";
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: "0.3rem",
      padding: "2px 8px", borderRadius: 999, fontSize: "0.8rem", fontWeight: 600,
      background: `${couleur}1a`, color: couleur,
    }}>
      {pct} %
    </span>
  );
}

export default function ImporterCohorte() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [fichierNom, setFichierNom] = useState<string | null>(null);
  const [chargement, setChargement] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [resultats, setResultats] = useState<ResultatItem[] | null>(null);
  const [n, setN] = useState(0);
  const [fichierBlob, setFichierBlob] = useState<File | null>(null);

  async function handleFichier(fichier: File) {
    setFichierNom(fichier.name);
    setErreur(null);
    setResultats(null);
    setFichierBlob(fichier);

    if (fichier.size > TAILLE_MAX_MO * 1024 * 1024) {
      setErreur(`Fichier trop volumineux (${(fichier.size / 1024 / 1024).toFixed(1)} Mo). Limite : ${TAILLE_MAX_MO} Mo.`);
      return;
    }

    setChargement(true);
    try {
      const form = new FormData();
      form.append("fichier", fichier);
      const reponse = await fetch(`${API_URL}/cohorte/scorer`, { method: "POST", body: form });
      if (!reponse.ok) {
        const corps = await reponse.json().catch(() => ({}));
        throw new Error(corps.detail ?? `Erreur ${reponse.status}`);
      }
      const data = await reponse.json();
      setResultats(data.resultats.map((r: Omit<ResultatItem, "rang">, i: number) => ({ rang: i + 1, ...r })));
      setN(data.n);
    } catch (e: unknown) {
      setErreur(e instanceof Error ? e.message : "Erreur inconnue");
    } finally {
      setChargement(false);
    }
  }

  async function exporterCSV() {
    if (!fichierBlob) return;
    const form = new FormData();
    form.append("fichier", fichierBlob);
    const reponse = await fetch(`${API_URL}/cohorte/scorer/export.csv`, { method: "POST", body: form });
    if (!reponse.ok) return;
    const blob = await reponse.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "cohorte_scores.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f) handleFichier(f);
  }

  return (
    <div style={{ padding: "1.5rem", maxWidth: "960px" }}>
      <h1 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "0.5rem" }}>
        Importer une cohorte
      </h1>
      <p style={{ color: "var(--texte-secondaire)", fontSize: "0.9rem", marginBottom: "1.75rem" }}>
        Scorez un groupe d'étudiants en déposant un fichier CSV au format OULAD.
        Colonnes obligatoires&nbsp;: <code>id_etudiant, genre, region, highest_education,
        imd_band, age_band, nb_tentatives_precedentes, credits_etudies</code>.
        Optionnelles&nbsp;: <code>total_clics_total, nb_semaines_actives, nb_soumissions, score_moyen, taux_retard</code>.
        Exemple&nbsp;: <a href={`${API_URL.replace('localhost:8000', 'localhost:8000')}`} style={{ color: "var(--accent, #6366f1)" }}>data/exemple_cohorte.csv</a>
        &nbsp;(200 lignes).
      </p>

      {/* Zone de dépôt */}
      <div
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        onClick={() => inputRef.current?.click()}
        style={{
          border: "2px dashed var(--bordure)",
          borderRadius: 10,
          padding: "2.5rem 1.5rem",
          textAlign: "center",
          cursor: "pointer",
          marginBottom: "1.5rem",
          transition: "border-color 0.2s",
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,text/csv"
          style={{ display: "none" }}
          onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFichier(f); }}
        />
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" width="36" height="36"
          style={{ color: "var(--texte-secondaire)", marginBottom: "0.75rem" }}>
          <path d="M12 16V8M9 11l3-3 3 3" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M3 16v1a3 3 0 003 3h12a3 3 0 003-3v-1" strokeLinecap="round" />
        </svg>
        <div style={{ color: "var(--texte-secondaire)", fontSize: "0.9rem" }}>
          {fichierNom ? (
            <span style={{ color: "var(--texte)" }}>📄 {fichierNom}</span>
          ) : (
            <>Glissez un fichier CSV ici ou <span style={{ color: "var(--accent, #6366f1)" }}>parcourez</span></>
          )}
        </div>
        <div style={{ color: "var(--texte-secondaire)", fontSize: "0.78rem", marginTop: "0.3rem" }}>
          Taille max : {TAILLE_MAX_MO} Mo
        </div>
      </div>

      {chargement && (
        <div style={{ textAlign: "center", color: "var(--texte-secondaire)", marginBottom: "1.5rem" }}>
          Calcul des scores en cours…
        </div>
      )}

      {erreur && (
        <div className="card" style={{ borderLeft: "4px solid #ef4444", background: "rgba(239,68,68,0.08)", marginBottom: "1.5rem", fontSize: "0.88rem" }}>
          {erreur}
        </div>
      )}

      {resultats && resultats.length > 0 && (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
            <span style={{ fontSize: "0.9rem", color: "var(--texte-secondaire)" }}>
              {n} étudiants scorés — triés par risque décroissant
            </span>
            <button
              className="bouton"
              style={{ fontSize: 13, padding: "5px 14px" }}
              onClick={exporterCSV}
            >
              Exporter CSV
            </button>
          </div>

          <div className="tableau-scroll">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Étudiant</th>
                  <th>Module</th>
                  <th>Score</th>
                  <th>Raisons</th>
                </tr>
              </thead>
              <tbody>
                {resultats.map((item) => (
                  <tr key={`${item.id_etudiant}-${item.id_module_presentation}-${item.rang}`}>
                    <td style={{ color: "var(--texte-secondaire)", fontSize: "0.82rem" }}>{item.rang}</td>
                    <td style={{ fontWeight: 500 }}>{item.id_etudiant}</td>
                    <td style={{ fontSize: "0.85rem" }}>
                      {item.code_module} {item.code_presentation}
                    </td>
                    <td><PastilleRisque score={item.risk_score} /></td>
                    <td style={{ fontSize: "0.82rem", color: "var(--texte-secondaire)", maxWidth: 320 }}>
                      {item.raisons.map((r, i) => (
                        <div key={i} style={{ marginBottom: 2 }}>• {r}</div>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
