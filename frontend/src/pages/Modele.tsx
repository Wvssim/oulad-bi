import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Chargement, Erreur } from "../components/Etat";
import { PastilleRisque } from "../components/Badges";
import { useApi } from "../hooks/useApi";
import InterventionModal from "../components/InterventionModal";

const SEUILS = [
  { label: "Élevé  ≥ 70 %", valeur: 0.7 },
  { label: "Modéré ≥ 50 %", valeur: 0.5 },
  { label: "Tous   ≥ 30 %", valeur: 0.3 },
];

const CAPACITES = [25, 50, 100, 200];

export default function Modele() {
  const [seuil, setSeuil] = useState(0.7);
  const [capacite, setCapacite] = useState(50);
  const [modal, setModal] = useState<{ idEtudiant: number; idModule: number | null } | null>(null);

  const req = useApi(
    () => api.fileAction(seuil, capacite),
    [seuil, capacite]
  );

  const kpis = req.donnees?.kpis ?? { n_a_risque: 0, n_sans_suivi: 0, n_avec_suivi: 0, couverture_pct: 0 };
  const priorites: any[] = req.donnees?.priorites ?? [];
  const dejaSuivis: any[] = req.donnees?.deja_suivis ?? [];

  return (
    <div>
      <h2>Priorités d'intervention</h2>
      <p className="sous-titre">
        Étudiants détectés à risque — sans accompagnement actif en cours.
      </p>

      {/* Contrôles */}
      <div style={{ display: "flex", gap: 20, marginBottom: 20, flexWrap: "wrap", alignItems: "center" }}>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span style={{ fontSize: 13, color: "var(--texte-att)" }}>Seuil de risque :</span>
          {SEUILS.map((s) => (
            <button
              key={s.valeur}
              onClick={() => setSeuil(s.valeur)}
              style={{
                padding: "5px 12px",
                borderRadius: 6,
                fontSize: 12,
                cursor: "pointer",
                border: `1px solid ${seuil === s.valeur ? "var(--texte)" : "var(--bordure)"}`,
                background: seuil === s.valeur ? "var(--surface-2)" : "transparent",
                color: seuil === s.valeur ? "var(--texte)" : "var(--texte-att)",
                fontWeight: seuil === s.valeur ? 600 : 400,
              }}
            >
              {s.label}
            </button>
          ))}
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span style={{ fontSize: 13, color: "var(--texte-att)" }}>Capacité / semaine :</span>
          {CAPACITES.map((c) => (
            <button
              key={c}
              onClick={() => setCapacite(c)}
              style={{
                padding: "5px 10px",
                borderRadius: 6,
                fontSize: 12,
                cursor: "pointer",
                border: `1px solid ${capacite === c ? "var(--texte)" : "var(--bordure)"}`,
                background: capacite === c ? "var(--surface-2)" : "transparent",
                color: capacite === c ? "var(--texte)" : "var(--texte-att)",
                fontWeight: capacite === c ? 600 : 400,
              }}
            >
              {c}
            </button>
          ))}
        </div>
        <a
          href={api.fileActionCsvUrl(seuil, capacite)}
          download="file_action.csv"
          style={{
            fontSize: 12,
            padding: "5px 12px",
            borderRadius: 6,
            border: "1px solid var(--bordure)",
            color: "var(--texte-att)",
            textDecoration: "none",
            marginLeft: "auto",
          }}
        >
          Exporter CSV
        </a>
      </div>

      {req.chargement && <Chargement />}
      {req.erreur && <Erreur message={req.erreur} />}

      {!req.chargement && !req.erreur && (
        <>
          {/* KPIs */}
          <div style={{ display: "flex", gap: 12, marginBottom: 24, flexWrap: "wrap" }}>
            <div className="carte-kpi">
              <div className="kpi-en-tete">
                <div className="libelle">Sans suivi</div>
                <div className="kpi-dot" style={{ color: "var(--rouge)", background: "rgba(239,68,68,0.10)" }}>à traiter</div>
              </div>
              <div className="valeur" style={{ color: "var(--rouge)" }}>{kpis.n_sans_suivi}</div>
              <div className="kpi-sous">aucune intervention ouverte</div>
            </div>
            <div className="carte-kpi">
              <div className="kpi-en-tete">
                <div className="libelle">Suivi en cours</div>
                <div className="kpi-dot" style={{ color: "var(--vert)", background: "rgba(34,197,94,0.10)" }}>pris en charge</div>
              </div>
              <div className="valeur" style={{ color: "var(--vert)" }}>{kpis.n_avec_suivi}</div>
              <div className="kpi-sous">intervention active</div>
            </div>
            <div className="carte-kpi">
              <div className="kpi-en-tete">
                <div className="libelle">Couverture</div>
                <div className="kpi-dot">taux</div>
              </div>
              <div className="valeur">{kpis.couverture_pct} %</div>
              <div className="kpi-sous">des cas à risque traités</div>
            </div>
            <div className="carte-kpi">
              <div className="kpi-en-tete">
                <div className="libelle">À contacter</div>
                <div className="kpi-dot">limite {capacite}</div>
              </div>
              <div className="valeur">{priorites.length}</div>
              <div className="kpi-sous">priorités cette semaine</div>
            </div>
          </div>

          {/* File prioritaire */}
          {priorites.length === 0 ? (
            <div className="carte" style={{ color: "var(--vert)", fontWeight: 500 }}>
              Tous les étudiants à risque ont une intervention ouverte, ou aucun ne dépasse le seuil.
            </div>
          ) : (
            <div className="carte" style={{ marginBottom: 24 }}>
              <h3 style={{ marginTop: 0, color: "var(--rouge)" }}>
                À contacter cette semaine — {priorites.length} sur {kpis.n_sans_suivi}
              </h3>
              <div className="tableau-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Étudiant</th>
                      <th>Module</th>
                      <th>Risque</th>
                      <th>Raisons</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {priorites.map((item: any) => (
                      <tr key={`${item.id_etudiant}-${item.id_module_presentation}`}>
                        <td>
                          <Link to={`/etudiants/${item.id_etudiant}`} style={{ fontWeight: 500 }}>
                            {item.id_etudiant}
                          </Link>
                        </td>
                        <td>{item.code_module} {item.code_presentation}</td>
                        <td><PastilleRisque score={item.risk_score} /></td>
                        <td style={{ fontSize: 12, color: "var(--texte-att)", maxWidth: 320 }}>
                          {item.raisons?.map((r: string, i: number) => (
                            <div key={i} style={{ marginBottom: 2 }}>• {r}</div>
                          ))}
                        </td>
                        <td>
                          <button
                            className="bouton"
                            style={{ fontSize: 12, padding: "4px 10px" }}
                            onClick={() => setModal({ idEtudiant: item.id_etudiant, idModule: item.id_module_presentation })}
                          >
                            + Intervenir
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Déjà pris en charge */}
          {dejaSuivis.length > 0 && (
            <div className="carte">
              <h3 style={{ marginTop: 0, color: "var(--vert)" }}>
                Suivi actif — {dejaSuivis.length} étudiant{dejaSuivis.length > 1 ? "s" : ""}
              </h3>
              <div className="tableau-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Étudiant</th>
                      <th>Module</th>
                      <th>Risque</th>
                      <th>Raisons</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dejaSuivis.map((item: any) => (
                      <tr key={`${item.id_etudiant}-${item.id_module_presentation}`} style={{ opacity: 0.6 }}>
                        <td><Link to={`/etudiants/${item.id_etudiant}`}>{item.id_etudiant}</Link></td>
                        <td>{item.code_module} {item.code_presentation}</td>
                        <td><PastilleRisque score={item.risk_score} /></td>
                        <td style={{ fontSize: 12, color: "var(--texte-att)", maxWidth: 320 }}>
                          {item.raisons?.map((r: string, i: number) => (
                            <div key={i} style={{ marginBottom: 2 }}>• {r}</div>
                          ))}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      {modal && (
        <InterventionModal
          idEtudiant={modal.idEtudiant}
          idModulePresentation={modal.idModule}
          onFerme={() => setModal(null)}
          onCree={() => {
            setModal(null);
            req.recharger();
          }}
        />
      )}
    </div>
  );
}
