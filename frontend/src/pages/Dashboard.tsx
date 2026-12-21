import { useEffect, useMemo, useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { Chargement, Erreur, Vide } from "../components/Etat";
import { useApi } from "../hooks/useApi";
import { useTheme } from "../hooks/useTheme";

type Tri = "alpha" | "reussite" | "abandon" | "echec";

const MODULE_LABELS: Record<string, string> = {
  AAA: "Cours 1", BBB: "Cours 2", CCC: "Cours 3", DDD: "Cours 4",
  EEE: "Cours 5", FFF: "Cours 6", GGG: "Cours 7",
};
const PERIODE_LABELS: Record<string, string> = { B: "Fév.", J: "Oct." };

function labelModule(code: string, pres: string): string {
  const nom = MODULE_LABELS[code] ?? code;
  const annee = String(pres).slice(0, 4);
  const sem = PERIODE_LABELS[String(pres).slice(-1)] ?? String(pres).slice(-1);
  return `${nom} — ${sem} ${annee}`;
}

export default function Dashboard() {
  const theme = useTheme();
  const isLight = theme === "light";
  const gridColor = isLight ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.05)";
  const barReussite = isLight ? "#1e293b" : "rgba(255,255,255,0.82)";
  const barAbandon  = isLight ? "#64748b" : "rgba(255,255,255,0.36)";
  const barEchec    = isLight ? "#cbd5e1" : "rgba(255,255,255,0.15)";
  const refLineColor = isLight ? "rgba(0,0,0,0.25)" : "rgba(255,255,255,0.25)";
  const tooltipStyle = {
    background: isLight ? "#ffffff" : "#1c1c1c",
    border: `1px solid ${isLight ? "rgba(0,0,0,0.12)" : "rgba(255,255,255,0.12)"}`,
    borderRadius: 8,
    fontSize: 13,
  };
  const labelStyle = { color: isLight ? "#71717a" : "#a1a1aa", marginBottom: 4 };
  const itemStyle = { color: isLight ? "#18181b" : "#f0f0f0" };

  const [codeModule, setCodeModule] = useState("");
  const [annee, setAnnee] = useState("");
  const [periode, setPeriode] = useState("");
  const [tri, setTri] = useState<Tri>("alpha");
  const [panneau, setPanneau] = useState(false);
  const pannTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const EXPLICATIONS: Record<Tri, { titre: string; corps: string }> = {
    alpha:    { titre: "", corps: "" },
    abandon:  { titre: "Tri : taux d'abandon ↓", corps: "Les modules avec le plus fort taux d'abandon apparaissent en premier — idéal pour identifier les parcours à risque." },
    reussite: { titre: "Tri : taux de réussite ↓", corps: "Les modules les plus performants sont mis en avant — utile pour identifier les bonnes pratiques pédagogiques." },
    echec:    { titre: "Tri : taux d'échec ↓", corps: "Les modules avec le plus d'échecs apparaissent en premier — priorité d'intervention identifiée." },
  };

  function changerTri(t: Tri) {
    setTri(t);
    if (t === "alpha") { setPanneau(false); return; }
    setPanneau(true);
    if (pannTimer.current) clearTimeout(pannTimer.current);
    pannTimer.current = setTimeout(() => setPanneau(false), 6000);
  }

  useEffect(() => () => { if (pannTimer.current) clearTimeout(pannTimer.current); }, []);

  const filtresActifs = codeModule !== "" || annee !== "" || periode !== "";

  const modulesReq = useApi(() => api.modules(), []);
  const kpisReq = useApi(
    () => api.kpis({ code_module: codeModule || undefined, annee: annee ? Number(annee) : undefined }),
    [codeModule, annee]
  );
  const parModuleReq = useApi(() => api.kpisParModule({ annee: annee ? Number(annee) : undefined }), [annee]);

  const annees = useMemo(() => {
    const vals = new Set((modulesReq.donnees ?? []).map((m) => m.annee));
    return Array.from(vals).sort();
  }, [modulesReq.donnees]);

  const codesModule = useMemo(() => {
    const vals = new Set((modulesReq.donnees ?? []).map((m) => m.code_module));
    return Array.from(vals).sort();
  }, [modulesReq.donnees]);

  const periodes = useMemo(() => {
    const vals = new Set((modulesReq.donnees ?? []).map((m) => {
      const p = String(m.code_presentation);
      return p.slice(-1);
    }));
    return Array.from(vals).sort();
  }, [modulesReq.donnees]);

  const donneesGraphique = useMemo(() => {
    let data = (parModuleReq.donnees ?? [])
      .filter((m) => !periode || String(m.code_presentation).endsWith(periode))
      .filter((m) => !codeModule || m.code_module === codeModule)
      .map((m) => ({
        module: labelModule(m.code_module, String(m.code_presentation)),
        "Réussite": Math.round(m.taux_reussite * 1000) / 10,
        "Abandon":  Math.round(m.taux_abandon  * 1000) / 10,
        "Échec":    Math.round(m.taux_echec    * 1000) / 10,
        nb: m.nb_inscriptions,
      }));

    if (tri === "reussite") data = [...data].sort((a, b) => b["Réussite"] - a["Réussite"]);
    else if (tri === "abandon") data = [...data].sort((a, b) => b["Abandon"] - a["Abandon"]);
    else if (tri === "echec")   data = [...data].sort((a, b) => b["Échec"]   - a["Échec"]);

    return data;
  }, [parModuleReq.donnees, periode, codeModule, tri]);

  const moyAbandon = useMemo(() => {
    if (!donneesGraphique.length) return 0;
    return Math.round(donneesGraphique.reduce((s, d) => s + d["Abandon"], 0) / donneesGraphique.length * 10) / 10;
  }, [donneesGraphique]);

  const top3Risque = useMemo(() =>
    [...donneesGraphique].sort((a, b) => b["Abandon"] - a["Abandon"]).slice(0, 3),
    [donneesGraphique]
  );

  const kpi = kpisReq.donnees;
  const rep = kpi?.repartition_resultats ?? {};
  const nbPass        = (rep["Pass"] ?? 0) + (rep["Distinction"] ?? 0);
  const nbWithdrawn   = rep["Withdrawn"] ?? 0;
  const nbFail        = rep["Fail"] ?? 0;
  const nbDistinction = rep["Distinction"] ?? 0;

  return (
    <div>
      <h2>Tableau de bord</h2>

      <div className="barre-filtres">
        <select value={codeModule} onChange={(e) => setCodeModule(e.target.value)}>
          <option value="">Tous les modules</option>
          {codesModule.map((c) => (
            <option key={c} value={c}>{MODULE_LABELS[c] ?? c}</option>
          ))}
        </select>
        <select value={annee} onChange={(e) => setAnnee(e.target.value)}>
          <option value="">Toutes les années</option>
          {annees.map((a) => (
            <option key={a} value={a}>Année {a}</option>
          ))}
        </select>
        <select value={periode} onChange={(e) => setPeriode(e.target.value)}>
          <option value="">Toutes les périodes</option>
          {periodes.map((p) => (
            <option key={p} value={p}>{PERIODE_LABELS[p] ?? `Période ${p}`}</option>
          ))}
        </select>
        {filtresActifs && (
          <button
            onClick={() => { setCodeModule(""); setAnnee(""); setPeriode(""); }}
            style={{ padding: "6px 14px", borderRadius: 6, border: "1px solid var(--bord)", background: "transparent", color: "var(--texte)", cursor: "pointer", fontSize: 13 }}
          >
            ✕ Réinitialiser
          </button>
        )}
      </div>

      {kpisReq.chargement && <Chargement />}
      {kpisReq.erreur && <Erreur message={kpisReq.erreur} />}
      {kpi && (
        <div className="grille-kpi">
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Étudiants</div>
              <div className="kpi-dot">uniques</div>
            </div>
            <div className="valeur">{kpi.nb_etudiants.toLocaleString("fr-FR")}</div>
            <div className="kpi-sous">inscrits</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Inscriptions</div>
              <div className="kpi-dot">total</div>
            </div>
            <div className="valeur">{kpi.nb_inscriptions.toLocaleString("fr-FR")}</div>
            <div className="kpi-sous">{nbDistinction.toLocaleString("fr-FR")} avec distinction</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Réussite</div>
              <div className="kpi-dot" style={{ color: "#4ade80", background: "rgba(74,222,128,0.10)" }}>↑ validés</div>
            </div>
            <div className="valeur">{(kpi.taux_reussite * 100).toFixed(1)} %</div>
            <div className="kpi-sous">{nbPass.toLocaleString("fr-FR")} inscrits</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Abandon</div>
              <div className="kpi-dot" style={{ color: "#f87171", background: "rgba(248,113,113,0.10)" }}>↓ désinscrits</div>
            </div>
            <div className="valeur">{(kpi.taux_abandon * 100).toFixed(1)} %</div>
            <div className="kpi-sous">{nbWithdrawn.toLocaleString("fr-FR")} désinscriptions</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Échec</div>
              <div className="kpi-dot" style={{ color: "#fb923c", background: "rgba(251,146,60,0.10)" }}>échoués</div>
            </div>
            <div className="valeur">{(kpi.taux_echec * 100).toFixed(1)} %</div>
            <div className="kpi-sous">{nbFail.toLocaleString("fr-FR")} résultats en échec</div>
          </div>
        </div>
      )}

      <div className="carte">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16, flexWrap: "wrap", gap: 8 }}>
          <h3 style={{ margin: 0 }}>Réussite / abandon / échec par module (%)</h3>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <span style={{ fontSize: 12, color: "var(--sous-texte)" }}>Trier par :</span>
            {(["alpha", "abandon", "reussite", "echec"] as Tri[]).map((t) => (
              <button
                key={t}
                onClick={() => changerTri(t)}
                style={{
                  padding: "4px 10px", borderRadius: 5, fontSize: 12, cursor: "pointer",
                  border: `1px solid ${tri === t ? "var(--texte)" : "var(--bord)"}`,
                  background: tri === t ? (isLight ? "#1e293b" : "rgba(255,255,255,0.1)") : "transparent",
                  color: tri === t ? "#fff" : "var(--sous-texte)",
                  transition: "all 0.18s ease",
                  transform: tri === t ? "scale(1.07)" : "scale(1)",
                  boxShadow: tri === t ? (isLight ? "0 2px 8px rgba(0,0,0,0.18)" : "0 2px 8px rgba(255,255,255,0.1)") : "none",
                }}
              >
                {t === "alpha" ? "A→Z" : t === "abandon" ? "Abandon" : t === "reussite" ? "Réussite" : "Échec"}
              </button>
            ))}
          </div>
        </div>
        {parModuleReq.chargement && <Chargement />}
        {parModuleReq.erreur && <Erreur message={parModuleReq.erreur} />}
        {parModuleReq.donnees && donneesGraphique.length === 0 && <Vide />}
        {parModuleReq.donnees && donneesGraphique.length > 0 && (
          <>
            <ResponsiveContainer width="100%" height={360} style={{ transition: "opacity 0.3s" }}>
              <BarChart data={donneesGraphique} margin={{ top: 4, right: 8, left: 0, bottom: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="module" angle={-40} textAnchor="end" interval={0} height={80} fontSize={11} stroke={isLight ? "#a1a1aa" : "#52525b"} tick={{ fill: isLight ? "#71717a" : "#71717a" }} />
                <YAxis unit="%" fontSize={12} stroke={isLight ? "#a1a1aa" : "#52525b"} tick={{ fill: isLight ? "#71717a" : "#71717a" }} domain={[0, 100]} />
                <Tooltip
                  formatter={(v, name, props) => [`${v} % (${(props.payload as { nb: number }).nb} inscrits)`, name]}
                  contentStyle={tooltipStyle}
                  labelStyle={labelStyle}
                  itemStyle={itemStyle}
                />
                <Legend />
                <ReferenceLine y={moyAbandon} stroke={refLineColor} strokeDasharray="4 4" label={{ value: `Moy. abandon ${moyAbandon}%`, fill: refLineColor, fontSize: 11, position: "insideTopRight" }} />
                <Bar dataKey="Réussite" fill={barReussite} radius={[3, 3, 0, 0]} />
                <Bar dataKey="Abandon"  fill={barAbandon}  radius={[3, 3, 0, 0]} />
                <Bar dataKey="Échec"    fill={barEchec}    radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginTop: 6, flexWrap: "wrap", gap: 4 }}>
              <div style={{ fontSize: 11, color: "var(--sous-texte)", fontStyle: "italic" }}>
                Codes anonymisés — dataset Open University UK (OULAD 2013-2014). Fév. = session février · Oct. = session octobre.
              </div>
              {tri !== "alpha" && (
                <div style={{
                  fontSize: 11, padding: "3px 10px", borderRadius: 20,
                  background: isLight ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.08)",
                  color: "var(--sous-texte)", border: `1px solid ${isLight ? "rgba(0,0,0,0.1)" : "rgba(255,255,255,0.1)"}`,
                  whiteSpace: "nowrap",
                }}>
                  {tri === "abandon"  ? "↓ Trié : taux d'abandon le plus élevé d'abord"
                 : tri === "reussite" ? "↓ Trié : taux de réussite le plus élevé d'abord"
                 :                      "↓ Trié : taux d'échec le plus élevé d'abord"}
                </div>
              )}
            </div>

            {top3Risque.length > 0 && (
              <div style={{ marginTop: 20 }}>
                <div style={{ fontSize: 12, color: "var(--sous-texte)", marginBottom: 8, fontWeight: 500, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Top 3 modules à risque (abandon le plus élevé)
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
                  {top3Risque.map((m, i) => (
                    <div key={m.module} style={{ padding: "10px 14px", borderRadius: 8, background: isLight ? "rgba(0,0,0,0.04)" : "rgba(255,255,255,0.04)", border: `1px solid ${isLight ? "rgba(0,0,0,0.08)" : "rgba(255,255,255,0.08)"}` }}>
                      <div style={{ fontSize: 11, color: "var(--sous-texte)", marginBottom: 4 }}>#{i + 1}</div>
                      <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 6 }}>{m.module}</div>
                      <div style={{ display: "flex", gap: 10, fontSize: 12 }}>
                        <span style={{ color: "#f87171" }}>Abandon {m["Abandon"]}%</span>
                        <span style={{ color: "var(--sous-texte)" }}>{m.nb} inscrits</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Panneau explicatif jury — bas à droite, disparaît après 6 s */}
      <div style={{
        position: "fixed", bottom: 28, right: 28, zIndex: 999,
        maxWidth: 320, padding: "14px 18px", borderRadius: 12,
        background: isLight ? "#1e293b" : "#f0f0f0",
        color: isLight ? "#f0f0f0" : "#1e293b",
        boxShadow: "0 8px 32px rgba(0,0,0,0.35)",
        transition: "opacity 0.4s ease, transform 0.4s ease",
        opacity: panneau ? 1 : 0,
        transform: panneau ? "translateY(0)" : "translateY(16px)",
        pointerEvents: panneau ? "auto" : "none",
      }}>
        <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 6 }}>
          {EXPLICATIONS[tri].titre}
        </div>
        <div style={{ fontSize: 12, lineHeight: 1.5, opacity: 0.85 }}>
          {EXPLICATIONS[tri].corps}
        </div>
        <button
          onClick={() => setPanneau(false)}
          style={{ position: "absolute", top: 8, right: 10, background: "none", border: "none", cursor: "pointer", fontSize: 14, opacity: 0.5, color: "inherit" }}
        >×</button>
      </div>
    </div>
  );
}
