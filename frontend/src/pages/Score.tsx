import { useEffect, useState } from "react";
import { api } from "../api/client";

type MetriquesData = Record<string, unknown>;

function Bloc({ titre, children }: { titre: string; children: React.ReactNode }) {
  return (
    <section style={{ marginBottom: "2rem" }}>
      <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--texte)" }}>
        {titre}
      </h2>
      {children}
    </section>
  );
}

function Carte({ children, style }: { children: React.ReactNode; style?: React.CSSProperties }) {
  return (
    <div className="card" style={{ fontSize: "0.9rem", lineHeight: 1.7, ...style }}>
      {children}
    </div>
  );
}

function Alerte({ texte }: { texte: string }) {
  return (
    <div className="card" style={{ borderLeft: "4px solid #f59e0b", background: "rgba(245,158,11,0.08)", fontSize: "0.88rem", lineHeight: 1.6 }}>
      {texte}
    </div>
  );
}

function BarreComparaison({ label, valeur, max, couleur }: { label: string; valeur: number; max: number; couleur: string }) {
  const pct = max > 0 ? (valeur / max) * 100 : 0;
  return (
    <div style={{ marginBottom: "0.75rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: "0.3rem", color: "var(--texte)" }}>
        <span>{label}</span>
        <span style={{ fontWeight: 600 }}>{(valeur * 100).toFixed(0)} %</span>
      </div>
      <div style={{ background: "var(--bordure)", borderRadius: 4, height: 20, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, background: couleur, height: "100%", borderRadius: 4, transition: "width 0.6s ease" }} />
      </div>
    </div>
  );
}

function SectionTechnique({ metriques }: { metriques: MetriquesData | null }) {
  const [ouvert, setOuvert] = useState(false);

  const sa = metriques ? (metriques as any)["split_aleatoire"]?.resultats?.gradient_boosting : null;
  const st = metriques ? (metriques as any)["split_temporel"]?.resultats?.gradient_boosting : null;
  const bv4 = metriques ? (metriques as any)["bootstrap_v4"] : null;
  const abl = metriques ? (metriques as any)["ablation_v4"] : null;
  const ccc = metriques ? (metriques as any)["tache_42_ccc"] : null;
  const sim = metriques ? (metriques as any)["simulation_utilite"] : null;

  const fmtAUC = (v: unknown) => (typeof v === "number" ? v.toFixed(4) : "…");
  const fmtPct = (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(1)} %` : "…");
  const fmtFPR = (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(1)} %` : "…");

  return (
    <section style={{ marginTop: "1.5rem", borderTop: "1px solid var(--bordure)", paddingTop: "1rem" }}>
      <button
        onClick={() => setOuvert((o) => !o)}
        style={{
          background: "none", border: "1px solid var(--bordure)", borderRadius: 6,
          padding: "0.4rem 0.9rem", cursor: "pointer", color: "var(--texte-secondaire)",
          fontSize: "0.85rem", display: "flex", alignItems: "center", gap: "0.4rem",
        }}
        aria-expanded={ouvert}
      >
        <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" width="14" height="14"
          style={{ transform: ouvert ? "rotate(90deg)" : "none", transition: "transform 0.2s" }}>
          <path d="M6 4l4 4-4 4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        Voir les détails techniques
      </button>

      {ouvert && (
        <div style={{ marginTop: "1.25rem" }}>
          {/* Performance */}
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.6rem", color: "var(--texte-secondaire)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Performance — deux protocoles
          </h3>
          <div style={{ overflowX: "auto", marginBottom: "1.5rem" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
              <thead>
                <tr>
                  {["Protocole", "AUC", "F1", "Précision", "Rappel"].map((h) => (
                    <th key={h} style={{ padding: "0.45rem 0.6rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr style={{ borderBottom: "1px solid var(--bordure)" }}>
                  <td style={{ padding: "0.4rem 0.6rem" }}>Validation aléatoire (80 / 20)</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(sa?.auc)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(sa?.f1)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(sa?.precision)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(sa?.rappel)}</td>
                </tr>
                <tr>
                  <td style={{ padding: "0.4rem 0.6rem" }}>Validation temporelle (2013 → 2014)</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(st?.auc)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(st?.f1)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(st?.precision)}</td>
                  <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC(st?.rappel)}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p style={{ fontSize: "0.78rem", color: "var(--texte-secondaire)", marginBottom: "1.5rem" }}>
            L'écart de −0,034 entre les deux AUC peut refléter un décalage entre années et un
            entraînement plus petit pour le protocole temporel ; effet CCC non établi (voir section CCC).
          </p>

          {/* Bootstrap IC95 */}
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.6rem", color: "var(--texte-secondaire)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Intervalles de confiance à 95 % (1 000 simulations bootstrap)
          </h3>
          {bv4 ? (
            <div style={{ overflowX: "auto", marginBottom: "1.5rem" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
                <thead>
                  <tr>
                    {["Protocole", "AUC", "IC 95 % AUC", "Lift top 10 %", "IC 95 % lift", "Gain d'AUC vs heuristique", "IC 95 % gain", "Avantage établi"].map((h) => (
                      <th key={h} style={{ padding: "0.45rem 0.6rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {[
                    { label: "Split aléatoire", d: bv4.aleatoire },
                    { label: "Split temporel", d: bv4.temporel },
                  ].map(({ label, d }) => (
                    <tr key={label} style={{ borderBottom: "1px solid var(--bordure)" }}>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{label}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{fmtAUC((d as any)?.auc_obs)}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>[{(d as any)?.ic95_auc?.[0]?.toFixed(4)}, {(d as any)?.ic95_auc?.[1]?.toFixed(4)}]</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(d as any)?.lift10_obs?.toFixed(4)}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>[{(d as any)?.ic95_lift10?.[0]?.toFixed(4)}, {(d as any)?.ic95_lift10?.[1]?.toFixed(4)}]</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>+{(d as any)?.diff_auc_obs?.toFixed(4)}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>[{(d as any)?.ic95_diff_auc?.[0]?.toFixed(4)}, {(d as any)?.ic95_diff_auc?.[1]?.toFixed(4)}]</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(d as any)?.diff_inclut_zero === false ? "✓ Oui" : "Non"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem", marginBottom: "1.5rem" }}>Chargement…</p>}

          {/* Simulation utilité */}
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.6rem", color: "var(--texte-secondaire)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Précision opérationnelle — top N % à risque
          </h3>
          <p style={{ fontSize: "0.78rem", color: "var(--texte-secondaire)", marginBottom: "0.5rem" }}>
            Proportion d'abandons réels parmi les N % d'étudiants les mieux classés. «&nbsp;Règle simple&nbsp;»
            = inactivité, retards et note. «&nbsp;File d'action&nbsp;» = modèle après exclusion des 20 % déjà signalés par la règle simple (simulation de suivi actif).
          </p>
          {sim ? (
            <div style={{ overflowX: "auto", marginBottom: "1.5rem" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
                <thead>
                  <tr>
                    {["Top N %", "Nb", "Au hasard", "Règle simple", "Modèle ML", "File d'action", "IC 95 % gain", "Établi"].map((h) => (
                      <th key={h} style={{ padding: "0.45rem 0.6rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {["top_1pct", "top_2pct", "top_5pct", "top_10pct"].map((key) => {
                    const d = (sim as any).aleatoire?.[key];
                    const ci = d?.diff_modele_vs_heuristique;
                    return (
                      <tr key={key} style={{ borderBottom: "1px solid var(--bordure)" }}>
                        <td style={{ padding: "0.4rem 0.6rem" }}>Top {d?.pct != null ? (d.pct * 100).toFixed(0) + " % (val. aléat.)" : key}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>~{d?.k_obs ?? "?"}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>{fmtPct(d?.precision_obs?.aleatoire)}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>{fmtPct(d?.precision_obs?.heuristique)}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>{fmtPct(d?.precision_obs?.modele)}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>{fmtPct(d?.precision_obs?.file_action)}</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>[{ci?.ic95_lower?.toFixed(3)}, {ci?.ic95_upper?.toFixed(3)}]</td>
                        <td style={{ padding: "0.4rem 0.6rem" }}>{ci?.etabli ? "✓ Oui" : "Non"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem", marginBottom: "1.5rem" }}>Chargement…</p>}

          {/* Ablation */}
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.6rem", color: "var(--texte-secondaire)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Ablation — impact du retrait des variables sensibles
          </h3>
          {abl ? (
            <div style={{ overflowX: "auto", marginBottom: "1.5rem" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
                <thead>
                  <tr>
                    {["Variables retirées", "AUC (val. alé.)", "Δ AUC", "FPR IMD 0–10 %", "FPR IMD 90–100 %"].map((h) => (
                      <th key={h} style={{ padding: "0.45rem 0.6rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries((abl as any).aleatoire ?? {}).map(([cle, v]: [string, any]) => (
                    <tr key={cle} style={{ borderBottom: "1px solid var(--bordure)" }}>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{cle === "reference" ? "Aucune (référence)" : cle.replace("sans_", "").replace(/_/g, ", ")}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{v?.auc?.toFixed(4)}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{v?.d_auc !== undefined ? (v.d_auc >= 0 ? "+" : "") + v.d_auc?.toFixed(4) : "—"}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{fmtFPR(v?.fpr_imd_0_10)}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{fmtFPR(v?.fpr_imd_90_100)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem", marginBottom: "1.5rem" }}>Chargement…</p>}

          {/* CCC */}
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.6rem", color: "var(--texte-secondaire)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Effet du module CCC — validation temporelle
          </h3>
          {ccc ? (
            <>
              <div style={{ overflowX: "auto", marginBottom: "0.5rem" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
                  <thead>
                    <tr>
                      {["Population testée", "N inscriptions", "AUC"].map((h) => (
                        <th key={h} style={{ padding: "0.45rem 0.6rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    <tr style={{ borderBottom: "1px solid var(--bordure)" }}>
                      <td style={{ padding: "0.4rem 0.6rem" }}>Toutes les inscriptions 2014 (CCC inclus)</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(ccc as any).n_test_tout_2014?.toLocaleString("fr-FR")}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(ccc as any).auc_temporel_tout_2014?.toFixed(4)}</td>
                    </tr>
                    <tr>
                      <td style={{ padding: "0.4rem 0.6rem" }}>Inscriptions 2014 — sans CCC</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(ccc as any).n_test_sans_ccc?.toLocaleString("fr-FR")}</td>
                      <td style={{ padding: "0.4rem 0.6rem" }}>{(ccc as any).auc_temporel_sans_ccc?.toFixed(4)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <p style={{ fontSize: "0.78rem", color: "var(--texte-secondaire)" }}>
                Note : AUC = {(ccc as any).auc_temporel_tout_2014?.toFixed(4)} provient d'un modèle réentraîné sur 2013 uniquement pour ce test,
                pas du modèle déployé (AUC 0,7914). Différence observée : {(ccc as any).diff_auc_obs > 0 ? "+" : ""}{(ccc as any).diff_auc_obs?.toFixed(4)},
                IC 95 % [{(ccc as any).ic95_diff?.[0]?.toFixed(4)}, {(ccc as any).ic95_diff?.[1]?.toFixed(4)}]
                → {(ccc as any).ic95_inclut_zero ? "IC inclut 0 — aucun effet établi." : "IC exclut 0 — effet établi."}
              </p>
            </>
          ) : <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>}
        </div>
      )}
    </section>
  );
}

export default function Score() {
  const [metriques, setMetriques] = useState<MetriquesData | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  useEffect(() => {
    api.metriquesModele()
      .then(setMetriques)
      .catch((e) => setErreur(e.message ?? "Erreur de chargement"));
  }, []);

  // Données pour le graphique "Est-ce que ça marche"
  // Top 5 %, validation temporelle — lues dans metrics.json
  const sim = metriques ? (metriques as any)["simulation_utilite"] : null;
  const top5tp = sim?.temporel?.top_5pct;
  const hasard = top5tp?.precision_obs?.aleatoire ?? null;
  const heuristique = top5tp?.precision_obs?.heuristique ?? null;
  const modele = top5tp?.precision_obs?.modele ?? null;
  const maxVal = Math.max(hasard ?? 0, heuristique ?? 0, modele ?? 0, 0.01);

  // Equité — FPR IMD depuis ablation_v4
  const abl = metriques ? (metriques as any)["ablation_v4"]?.aleatoire : null;
  const fprRef0_10 = abl?.reference?.fpr_imd_0_10;
  const fprRef90_100 = abl?.reference?.fpr_imd_90_100;
  const fprSans0_10 = abl?.sans_TOUTES?.fpr_imd_0_10;
  const fprSans90_100 = abl?.sans_TOUTES?.fpr_imd_90_100;

  return (
    <div style={{ padding: "1.5rem", maxWidth: "820px" }}>
      <h1 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "0.5rem" }}>
        Comprendre le score
      </h1>
      <p style={{ color: "var(--texte-secondaire)", fontSize: "0.9rem", marginBottom: "2rem" }}>
        Ce que le modèle fait, comment l'interpréter, ce qu'il ne sait pas.
      </p>

      {erreur && (
        <Alerte texte={`Métriques indisponibles : ${erreur}. Les valeurs de référence restent affichées dans la section technique.`} />
      )}

      {/* 1. À quoi ça sert */}
      <Bloc titre="À quoi ça sert">
        <Carte>
          <p style={{ margin: 0 }}>
            Le modèle classe les étudiants inscrits à un module <strong>du plus au moins susceptible d'abandonner</strong>,
            d'après ce qui s'est passé pendant leurs <strong>4 premières semaines</strong> : activité sur la plateforme,
            devoirs remis, scores obtenus.
          </p>
          <p style={{ marginTop: "0.75rem", marginBottom: 0 }}>
            L'objectif est de <strong>prioriser les contacts</strong> : un tuteur qui peut contacter 50 étudiants
            par semaine s'adressera en premier à ceux qui ont le score le plus élevé, plutôt que de les choisir au hasard.
          </p>
        </Carte>
      </Bloc>

      {/* 2. Comment le lire */}
      <Bloc titre="Comment le lire">
        <Carte style={{ borderLeft: "4px solid var(--accent, #6366f1)" }}>
          <p style={{ margin: 0 }}>
            Le score est un <strong>indice de risque relatif</strong>, pas une probabilité.
            Un score de <strong>0,85 ne signifie pas « 85 % de chances d'abandonner »</strong>.
          </p>
          <p style={{ marginTop: "0.75rem", marginBottom: 0 }}>
            Ce score sert uniquement à <strong>classer</strong> les étudiants entre eux.
            Un score de 0,85 veut dire : « parmi tous les étudiants de cette cohorte,
            cet étudiant fait partie de ceux qui ressemblent le plus au profil d'abandon ».
          </p>
        </Carte>
      </Bloc>

      {/* 3. Est-ce que ça marche */}
      <Bloc titre="Est-ce que ça marche">
        <Carte>
          <p style={{ marginTop: 0, marginBottom: "1.25rem", color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>
            Parmi les <strong>5 % d'étudiants les mieux classés</strong> (validation sur l'année 2014),
            quelle proportion a réellement abandonné ?
          </p>
          {hasard !== null ? (
            <div style={{ maxWidth: 480 }}>
              <BarreComparaison label="Au hasard (taux de base)" valeur={hasard} max={maxVal} couleur="var(--bordure)" />
              <BarreComparaison label="Règle simple (inactivité, retards, note)" valeur={heuristique ?? 0} max={maxVal} couleur="#f59e0b" />
              <BarreComparaison label="Modèle ML (gradient boosting)" valeur={modele ?? 0} max={maxVal} couleur="#6366f1" />
            </div>
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement des métriques…</p>
          )}
          <p style={{ marginTop: "0.9rem", marginBottom: 0, fontSize: "0.8rem", color: "var(--texte-secondaire)" }}>
            Validation temporelle, top 5 % — source : metrics.json.
          </p>
        </Carte>
      </Bloc>

      {/* 4. Ce qu'il ne sait pas */}
      <Bloc titre="Ce qu'il ne sait pas">
        <Carte>
          <ul style={{ margin: 0, paddingLeft: "1.2rem", lineHeight: 2 }}>
            <li><strong>Difficultés personnelles, financières ou de santé</strong> — ces situations ne figurent pas dans les données.</li>
            <li><strong>Données OULAD 2013-2014</strong> — université ouverte britannique. Les profils et les modules peuvent différer dans un autre contexte.</li>
            <li><strong>Réentraînement nécessaire</strong> pour un autre établissement — le modèle actuel ne généralise pas directement.</li>
            <li><strong>Moins fiable pour les 55 ans et plus</strong> — AUC 0,74 (n&nbsp;=&nbsp;42 dans le jeu de test), faible représentation.</li>
            <li><strong>Variables sensibles utilisées</strong> — genre, tranche de revenu (IMD), région, niveau d'éducation. L'ablation montre que les supprimer dégrade peu la performance mais ne suffit pas à éliminer les écarts de FPR.</li>
            <li><strong>36 % des inscriptions sans note</strong> dans la fenêtre de 4 semaines — ces étudiants sont signalés par le flag <em>aucune_soumission</em>, ce qui représente un signal fort mais binaire.</li>
            <li><strong>Aucune mesure d'impact des interventions</strong> — le modèle dit qui contacter, pas si le contact a servi.</li>
          </ul>
        </Carte>
      </Bloc>

      {/* 5. Équité */}
      <Bloc titre="Équité">
        <Carte>
          <p style={{ marginTop: 0, marginBottom: "0.75rem" }}>
            Le taux de <strong>faux positifs</strong> (étudiant signalé mais qui ne abandonne pas)
            varie selon la <strong>tranche de revenu IMD</strong>&nbsp;:
          </p>
          {fprRef0_10 !== undefined ? (
            <div style={{ overflowX: "auto" }}>
              <table style={{ borderCollapse: "collapse", fontSize: "0.85rem" }}>
                <thead>
                  <tr>
                    <th style={{ padding: "0.4rem 0.75rem", textAlign: "left", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>Groupe IMD</th>
                    <th style={{ padding: "0.4rem 0.75rem", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>FPR — toutes variables</th>
                    <th style={{ padding: "0.4rem 0.75rem", borderBottom: "1px solid var(--bordure)", color: "var(--texte-secondaire)" }}>FPR — sans variables sensibles</th>
                  </tr>
                </thead>
                <tbody>
                  <tr style={{ borderBottom: "1px solid var(--bordure)" }}>
                    <td style={{ padding: "0.4rem 0.75rem" }}>IMD 0–10 % (très défavorisé)</td>
                    <td style={{ padding: "0.4rem 0.75rem", textAlign: "center", color: "#ef4444" }}>{(fprRef0_10 * 100).toFixed(1)} %</td>
                    <td style={{ padding: "0.4rem 0.75rem", textAlign: "center", color: "#f59e0b" }}>{fprSans0_10 !== undefined ? (fprSans0_10 * 100).toFixed(1) + " %" : "—"}</td>
                  </tr>
                  <tr>
                    <td style={{ padding: "0.4rem 0.75rem" }}>IMD 90–100 % (plus favorisé)</td>
                    <td style={{ padding: "0.4rem 0.75rem", textAlign: "center" }}>{(fprRef90_100 * 100).toFixed(1)} %</td>
                    <td style={{ padding: "0.4rem 0.75rem", textAlign: "center" }}>{fprSans90_100 !== undefined ? (fprSans90_100 * 100).toFixed(1) + " %" : "—"}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          ) : (
            <p style={{ color: "var(--texte-secondaire)", fontSize: "0.85rem" }}>Chargement…</p>
          )}
          <p style={{ marginTop: "0.75rem", marginBottom: 0, fontSize: "0.82rem", color: "var(--texte-secondaire)" }}>
            L'écart de FPR entre les tranches IMD les plus défavorisées et les plus favorisées
            persiste même après suppression de toutes les variables sensibles (genre, âge, IMD, région, éducation).
            Cela suggère un biais résiduel dans les signaux comportementaux eux-mêmes.
            Source : ablation_v4, section aleatoire.
          </p>
        </Carte>
      </Bloc>

      {/* 6. Section technique repliée */}
      <SectionTechnique metriques={metriques} />
    </div>
  );
}
