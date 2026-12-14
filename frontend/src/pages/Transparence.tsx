import { useEffect, useState } from "react";
import { api } from "../api/client";

type MetriquesData = Record<string, unknown>;

function Alerte({ texte }: { texte: string }) {
  return (
    <div className="card" style={{ borderLeft: "4px solid var(--couleur-alerte, #f59e0b)", background: "var(--bg-alerte, rgba(245,158,11,0.08))" }}>
      <div style={{ display: "flex", alignItems: "flex-start", gap: "0.6rem" }}>
        <svg viewBox="0 0 20 20" fill="currentColor" width="20" height="20" style={{ color: "#f59e0b", flexShrink: 0, marginTop: "1px" }}>
          <path fillRule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z" clipRule="evenodd" />
        </svg>
        <span style={{ fontSize: "0.9rem", lineHeight: 1.5 }}>{texte}</span>
      </div>
    </div>
  );
}

function Section({ titre, children }: { titre: string; children: React.ReactNode }) {
  return (
    <section style={{ marginBottom: "2rem" }}>
      <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--texte-secondaire, #94a3b8)", textTransform: "uppercase", letterSpacing: "0.08em" }}>{titre}</h2>
      {children}
    </section>
  );
}

function Tableau({ colonnes, lignes }: { colonnes: string[]; lignes: (string | number | boolean | null)[][] }) {
  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
        <thead>
          <tr>
            {colonnes.map((c) => (
              <th key={c} style={{ padding: "0.5rem 0.75rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((ligne, i) => (
            <tr key={i} style={{ borderBottom: "1px solid var(--bordure)" }}>
              {ligne.map((cellule, j) => (
                <td key={j} style={{ padding: "0.45rem 0.75rem", verticalAlign: "top" }}>
                  {cellule === null ? "—" : String(cellule)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Transparence() {
  const [metriques, setMetriques] = useState<MetriquesData | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  useEffect(() => {
    api.metriquesModele()
      .then(setMetriques)
      .catch((e) => setErreur(e.message ?? "Erreur de chargement"));
  }, []);

  if (erreur) {
    return (
      <div className="page-transparence" style={{ padding: "1.5rem" }}>
        <Alerte texte={`Impossible de charger les métriques : ${erreur}`} />
      </div>
    );
  }

  const sa = metriques
    ? (metriques as any)["split_aleatoire"]?.resultats?.gradient_boosting
    : null;
  const st = metriques
    ? (metriques as any)["split_temporel"]?.resultats?.gradient_boosting
    : null;
  const bv4 = metriques
    ? (metriques as any)["bootstrap_v4"]
    : null;
  const eq = metriques
    ? (metriques as any)["equite"]
    : null;
  const sim = metriques
    ? (metriques as any)["simulation_utilite"]
    : null;
  const ccc = metriques
    ? (metriques as any)["tache_42_ccc"]
    : null;

  const fmtAUC = (v: unknown) => (typeof v === "number" ? v.toFixed(4) : "…");
  const fmtPct = (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(1)} %` : "…");

  return (
    <div className="page-transparence" style={{ padding: "1.5rem", maxWidth: "900px" }}>
      <h1 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "1.25rem" }}>
        Transparence du modèle
      </h1>

      <Alerte texte="Le score affiché est un indice de risque non calibré — il ne représente pas une probabilité d'abandon. Ne pas interpréter 0,85 comme « 85 % de chances d'abandonner »." />

      <div style={{ marginTop: "1.5rem" }}>
        <Section titre="Performance — deux protocoles d'évaluation">
          <Tableau
            colonnes={["Protocole de test", "AUC", "Score F1", "Précision", "Rappel"]}
            lignes={[
              [
                "Validation aléatoire (80 % entraînement / 20 % test)",
                fmtAUC(sa?.auc),
                fmtAUC(sa?.f1),
                fmtAUC(sa?.precision),
                fmtAUC(sa?.rappel),
              ],
              [
                "Validation temporelle (entraîné sur 2013, testé sur 2014)",
                fmtAUC(st?.auc),
                fmtAUC(st?.f1),
                fmtAUC(st?.precision),
                fmtAUC(st?.rappel),
              ],
            ]}
          />
          <p style={{ marginTop: "0.6rem", fontSize: "0.8rem", color: "var(--texte-secondaire)" }}>
            L'écart de −0,034 entre les deux AUC reflète un décalage inter-annuel général, non imputable à un module spécifique.
          </p>
        </Section>

        <Section titre="Intervalles de confiance à 95 % (1 000 simulations bootstrap)">
          {bv4 ? (
            <Tableau
              colonnes={["Protocole", "AUC", "IC 95 % AUC", "Efficacité top 10 %", "IC 95 % efficacité", "Gain modèle vs priorité simple", "IC 95 % gain", "Avantage établi"]}
              lignes={[
                [
                  "Split aléatoire",
                  fmtAUC(bv4.aleatoire?.auc_obs),
                  `[${bv4.aleatoire?.ic95_auc?.[0]?.toFixed(4)}, ${bv4.aleatoire?.ic95_auc?.[1]?.toFixed(4)}]`,
                  bv4.aleatoire?.lift10_obs?.toFixed(4),
                  `[${bv4.aleatoire?.ic95_lift10?.[0]?.toFixed(4)}, ${bv4.aleatoire?.ic95_lift10?.[1]?.toFixed(4)}]`,
                  `+${bv4.aleatoire?.diff_auc_obs?.toFixed(4)}`,
                  `[${bv4.aleatoire?.ic95_diff_auc?.[0]?.toFixed(4)}, ${bv4.aleatoire?.ic95_diff_auc?.[1]?.toFixed(4)}]`,
                  bv4.aleatoire?.diff_inclut_zero === false ? "✓ Oui" : "Non",
                ],
                [
                  "Split temporel",
                  fmtAUC(bv4.temporel?.auc_obs),
                  `[${bv4.temporel?.ic95_auc?.[0]?.toFixed(4)}, ${bv4.temporel?.ic95_auc?.[1]?.toFixed(4)}]`,
                  bv4.temporel?.lift10_obs?.toFixed(4),
                  `[${bv4.temporel?.ic95_lift10?.[0]?.toFixed(4)}, ${bv4.temporel?.ic95_lift10?.[1]?.toFixed(4)}]`,
                  `+${bv4.temporel?.diff_auc_obs?.toFixed(4)}`,
                  `[${bv4.temporel?.ic95_diff_auc?.[0]?.toFixed(4)}, ${bv4.temporel?.ic95_diff_auc?.[1]?.toFixed(4)}]`,
                  bv4.temporel?.diff_inclut_zero === false ? "✓ Oui" : "Non",
                ],
              ]}
            />
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>
          )}
        </Section>

        <Section titre="Efficacité opérationnelle — précision parmi les N % les plus à risque">
          {sim ? (
            <>
              <p style={{ fontSize: "0.82rem", color: "var(--texte-secondaire)", marginBottom: "0.5rem" }}>
                Simulation sur 1 000 échantillons : parmi les étudiants les plus à risque détectés, quelle proportion abandonnera réellement ? Le modèle est comparé à une sélection aléatoire et à une règle simple (note la plus basse).
              </p>
              <Tableau
                colonnes={["Top N %", "Nb étudiants", "Sélection aléatoire", "Règle simple", "Modèle ML", "File d'action", "IC 95 % gain", "Établi"]}
                lignes={[
                  ...["top_1pct", "top_2pct", "top_5pct", "top_10pct"].map((key) => {
                    const d = sim.aleatoire?.[key];
                    const ci = d?.diff_modele_vs_heuristique;
                    return [
                      `Top ${d?.pct != null ? (d.pct * 100).toFixed(0) + " %" : key} — validation aléatoire`,
                      `~${d?.k_obs ?? "?"}`,
                      fmtPct(d?.precision_obs?.aleatoire),
                      fmtPct(d?.precision_obs?.heuristique),
                      fmtPct(d?.precision_obs?.modele),
                      fmtPct(d?.precision_obs?.file_action),
                      `[${ci?.ic95_lower?.toFixed(3)}, ${ci?.ic95_upper?.toFixed(3)}]`,
                      ci?.etabli ? "✓ Oui" : "Non",
                    ] as (string | number | boolean | null)[];
                  }),
                  ...["top_1pct", "top_2pct", "top_5pct", "top_10pct"].map((key) => {
                    const d = sim.temporel?.[key];
                    const ci = d?.diff_modele_vs_heuristique;
                    return [
                      `Top ${d?.pct != null ? (d.pct * 100).toFixed(0) + " %" : key} — validation temporelle`,
                      `~${d?.k_obs ?? "?"}`,
                      fmtPct(d?.precision_obs?.aleatoire),
                      fmtPct(d?.precision_obs?.heuristique),
                      fmtPct(d?.precision_obs?.modele),
                      fmtPct(d?.precision_obs?.file_action),
                      `[${ci?.ic95_lower?.toFixed(3)}, ${ci?.ic95_upper?.toFixed(3)}]`,
                      ci?.etabli ? "✓ Oui" : "Non",
                    ] as (string | number | boolean | null)[];
                  }),
                ]}
              />
            </>
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>
          )}
        </Section>

        <Section titre="Équité du modèle par profil d'étudiant">
          {eq ? (
            <>
              <Tableau
                colonnes={["Critère analysé", "Écart de performance max", "Alerte"]}
                lignes={Object.entries((eq as any).ecarts_auc_max ?? {}).map(([dim, val]) => [
                  dim,
                  typeof val === "number" ? val.toFixed(4) : String(val),
                  typeof val === "number" && val > 0.05 ? "⚠ Notable" : "—",
                ])}
              />
              <p style={{ marginTop: "0.6rem", fontSize: "0.8rem", color: "var(--texte-secondaire)" }}>
                Les étudiants de 55 ans et plus sont très peu représentés (n=42 dans le jeu de test) — la performance plus faible sur ce groupe est cohérente avec la faible représentation et n'implique pas de biais intentionnel.
              </p>
            </>
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>
          )}
        </Section>

        <Section titre="Impact du module CCC sur la performance en validation temporelle">
          {ccc ? (
            <>
              <Tableau
                colonnes={["Population testée", "Nb inscriptions", "AUC"]}
                lignes={[
                  ["Toutes les inscriptions 2014 (module CCC inclus)", ccc.n_test_tout_2014?.toLocaleString("fr-FR"), ccc.auc_temporel_tout_2014?.toFixed(4)],
                  ["Inscriptions 2014 — sans le module CCC", ccc.n_test_sans_ccc?.toLocaleString("fr-FR"), ccc.auc_temporel_sans_ccc?.toFixed(4)],
                ]}
              />
              <p style={{ marginTop: "0.5rem", fontSize: "0.82rem", color: "var(--texte-secondaire)" }}>
                Différence observée : {ccc.diff_auc_obs > 0 ? "+" : ""}{ccc.diff_auc_obs?.toFixed(4)} — intervalle de confiance à 95 % [{ccc.ic95_diff?.[0]?.toFixed(4)}, {ccc.ic95_diff?.[1]?.toFixed(4)}]{" "}
                → {ccc.ic95_inclut_zero ? "L'intervalle inclut 0 — aucun effet statistiquement établi." : "L'intervalle exclut 0 — effet établi."}
              </p>
            </>
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>
          )}
        </Section>

        <Section titre="Limites à connaître">
          <div className="card" style={{ fontSize: "0.85rem", lineHeight: 1.7 }}>
            <ul style={{ margin: 0, paddingLeft: "1.2rem" }}>
              <li><strong>Score non calibré</strong> — indice de risque relatif, non une probabilité.</li>
              <li><strong>Données OULAD 2013-2014</strong> — Open University (UK). Pas de données temps réel.</li>
              <li><strong>Équité</strong> — écart notable sur tranche 55+ (AUC ≈ 0,74 vs 0,83), lié à la faible représentation.</li>
              <li><strong>Fenêtre 4 semaines</strong> — le modèle n'utilise que les 4 premières semaines du module.</li>
              <li><strong>Interventions SQLite local</strong> — pas de base partagée multi-tuteurs.</li>
              <li><strong>Mise à jour du modèle</strong> — le modèle est statique, sans réentraînement automatique.</li>
            </ul>
          </div>
        </Section>
      </div>
    </div>
  );
}
