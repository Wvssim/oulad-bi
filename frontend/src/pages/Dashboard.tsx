import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { Chargement, Erreur, Vide } from "../components/Etat";
import { useApi } from "../hooks/useApi";
import { useTheme } from "../hooks/useTheme";

export default function Dashboard() {
  const theme = useTheme();
  const isLight = theme === "light";
  const gridColor = isLight ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.05)";
  const barReussite = isLight ? "#1e293b" : "rgba(255,255,255,0.82)";
  const barAbandon  = isLight ? "#64748b" : "rgba(255,255,255,0.36)";
  const barEchec    = isLight ? "#cbd5e1" : "rgba(255,255,255,0.15)";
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

  const donneesGraphique = (parModuleReq.donnees ?? []).map((m) => ({
    module: `${m.code_module} ${m.code_presentation}`,
    "Réussite": Math.round(m.taux_reussite * 1000) / 10,
    "Abandon": Math.round(m.taux_abandon * 1000) / 10,
    "Échec": Math.round(m.taux_echec * 1000) / 10,
  }));

  return (
    <div>
      <h2>Tableau de bord</h2>

      <div className="barre-filtres">
        <select value={codeModule} onChange={(e) => setCodeModule(e.target.value)}>
          <option value="">Tous les modules</option>
          {codesModule.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <select value={annee} onChange={(e) => setAnnee(e.target.value)}>
          <option value="">Toutes les années</option>
          {annees.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </select>
      </div>

      {kpisReq.chargement && <Chargement />}
      {kpisReq.erreur && <Erreur message={kpisReq.erreur} />}
      {kpisReq.donnees && (
        <div className="grille-kpi">
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Étudiants</div>
              <div className="kpi-dot">uniques</div>
            </div>
            <div className="valeur">{kpisReq.donnees.nb_etudiants.toLocaleString("fr-FR")}</div>
            <div className="kpi-sous">inscrits</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Inscriptions</div>
              <div className="kpi-dot">total</div>
            </div>
            <div className="valeur">{kpisReq.donnees.nb_inscriptions.toLocaleString("fr-FR")}</div>
            <div className="kpi-sous">module-étudiant</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Réussite</div>
              <div className="kpi-dot" style={{ color: "#4ade80", background: "rgba(74,222,128,0.10)" }}>↑ pass</div>
            </div>
            <div className="valeur">{(kpisReq.donnees.taux_reussite * 100).toFixed(1)} %</div>
            <div className="kpi-sous">pass + distinction</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Abandon</div>
              <div className="kpi-dot" style={{ color: "#f87171", background: "rgba(248,113,113,0.10)" }}>↓ withdrawn</div>
            </div>
            <div className="valeur">{(kpisReq.donnees.taux_abandon * 100).toFixed(1)} %</div>
            <div className="kpi-sous">désinscriptions</div>
          </div>
          <div className="carte-kpi">
            <div className="kpi-en-tete">
              <div className="libelle">Échec</div>
              <div className="kpi-dot" style={{ color: "#fb923c", background: "rgba(251,146,60,0.10)" }}>fail</div>
            </div>
            <div className="valeur">{(kpisReq.donnees.taux_echec * 100).toFixed(1)} %</div>
            <div className="kpi-sous">résultats fail</div>
          </div>
        </div>
      )}

      <div className="carte">
        <h3>Réussite / abandon / échec par module (%)</h3>
        {parModuleReq.chargement && <Chargement />}
        {parModuleReq.erreur && <Erreur message={parModuleReq.erreur} />}
        {parModuleReq.donnees && donneesGraphique.length === 0 && <Vide />}
        {parModuleReq.donnees && donneesGraphique.length > 0 && (
          <ResponsiveContainer width="100%" height={360}>
            <BarChart data={donneesGraphique} margin={{ top: 4, right: 8, left: 0, bottom: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
              <XAxis dataKey="module" angle={-35} textAnchor="end" interval={0} height={70} fontSize={12} stroke={isLight ? "#a1a1aa" : "#52525b"} tick={{ fill: isLight ? "#71717a" : "#71717a" }} />
              <YAxis unit="%" fontSize={12} stroke={isLight ? "#a1a1aa" : "#52525b"} tick={{ fill: isLight ? "#71717a" : "#71717a" }} />
              <Tooltip
                formatter={(v) => `${v} %`}
                contentStyle={tooltipStyle}
                labelStyle={labelStyle}
                itemStyle={itemStyle}
              />
              <Legend />
              <Bar dataKey="Réussite" fill={barReussite} radius={[3, 3, 0, 0]} />
              <Bar dataKey="Abandon"  fill={barAbandon}  radius={[3, 3, 0, 0]} />
              <Bar dataKey="Échec"    fill={barEchec}    radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
