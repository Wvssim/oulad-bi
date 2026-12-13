import { Chargement, Erreur } from "../components/Etat";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";

function Metrique({ label, valeur }: { label: string; valeur: string | number }) {
  return (
    <div className="metrique-carte">
      <div className="valeur">{valeur}</div>
      <div className="label">{label}</div>
    </div>
  );
}

export default function Modele() {
  const req = useApi(() => api.metriquesModele(), []);

  return (
    <div>
      <h2>Transparence du modèle</h2>

      <div className="boite-avertissement">
        ⚠ <strong>Avertissement :</strong> Ce modèle est un <em>outil d'aide à la décision</em>,
        jamais un instrument de sanction. Les scores sont des <strong>indices de risque, non calibrés</strong> :
        ils servent à prioriser, pas à estimer une probabilité. Toute
        décision d'intervention doit reposer sur une appréciation humaine globale de la situation de
        l'étudiant.
      </div>

      {req.chargement && <Chargement />}
      {req.erreur && <Erreur message={req.erreur} />}

      {req.donnees && !req.donnees.disponible && (
        <Erreur message={req.donnees.message ?? "Métriques indisponibles."} />
      )}

      {req.donnees && req.donnees.disponible && (
        <>
          <section style={{ marginBottom: 24 }}>
            <h3>Informations générales</h3>
            <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
              <Metrique label="Version" valeur={req.donnees.version ?? "—"} />
              <Metrique label="Date d'entraînement" valeur={req.donnees.date_entrainement ?? "—"} />
              <Metrique label="Modèle retenu" valeur={req.donnees.modele_retenu ?? "—"} />
              <Metrique label="Fenêtre features" valeur={req.donnees.fenetre_features ?? "—"} />
            </div>
            <p style={{ marginTop: 12, fontSize: "0.9em", color: "var(--texte-att)" }}>
              <strong>Cible :</strong> {req.donnees.cible}
              {" · "}
              <strong>Données :</strong> {req.donnees.n_inscriptions_total?.toLocaleString("fr-FR")} inscriptions
              (OULAD 2013-2014)
            </p>
            <p style={{ fontSize: "0.88em", color: "var(--texte-att-2)", marginTop: 4 }}>
              {req.donnees.audit_fuite}
            </p>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>Performances (split aléatoire 80/20 par étudiant)</h3>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Modèle</th>
                    <th>AUC</th>
                    <th>F1</th>
                    <th>Précision</th>
                    <th>Rappel</th>
                    <th>Brier</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.values(req.donnees.split_aleatoire?.resultats ?? {}).map((m: unknown) => {
                    const met = m as Record<string, string | number>;
                    const estRetenu = met.modele === req.donnees.modele_retenu || met.modele === "Gradient Boosting";
                    return (
                      <tr key={met.modele as string}
                          style={estRetenu ? { fontWeight: 600, background: "rgba(59,130,246,0.08)" } : {}}>
                        <td>{met.modele as string}</td>
                        <td>{(met.auc as number).toFixed(4)}</td>
                        <td>{(met.f1 as number).toFixed(4)}</td>
                        <td>{(met.precision as number)?.toFixed(4) ?? "—"}</td>
                        <td>{(met.rappel as number)?.toFixed(4) ?? "—"}</td>
                        <td>{(met.brier as number)?.toFixed(4) ?? "—"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>Validation temporelle (entraîné sur 2013, testé sur 2014)</h3>
            <p style={{ fontSize: "0.9em", color: "var(--texte-att)" }}>
              {req.donnees.split_temporel?.description}
              {" · "}n_train={req.donnees.split_temporel?.n_train_2013?.toLocaleString("fr-FR")}
              {" · "}n_test={req.donnees.split_temporel?.n_test_2014?.toLocaleString("fr-FR")}
            </p>
            {req.donnees.split_temporel?.modules_seulement_2014?.length > 0 && (
              <p style={{ fontSize: "0.88em", color: "var(--texte-att-2)" }}>
                Modules présents uniquement en 2014 :{" "}
                {req.donnees.split_temporel.modules_seulement_2014.join(", ")}.
              </p>
            )}
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Modèle</th>
                    <th>AUC</th>
                    <th>F1</th>
                    <th>Brier</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.values(req.donnees.split_temporel?.resultats ?? {}).map((m: unknown) => {
                    const met = m as Record<string, string | number>;
                    return (
                      <tr key={met.modele as string}>
                        <td>{met.modele as string}</td>
                        <td>{(met.auc as number).toFixed(4)}</td>
                        <td>{(met.f1 as number).toFixed(4)}</td>
                        <td>{(met.brier as number)?.toFixed(4) ?? "—"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>AUC selon la précocité de l'alerte</h3>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Semaine max</th>
                    <th>GB — AUC</th>
                    <th>LR — AUC</th>
                    <th>RF — AUC</th>
                  </tr>
                </thead>
                <tbody>
                  {(req.donnees.fenetres_alerte ?? []).map((f: Record<string, unknown>) => (
                    <tr key={f.semaine_max as number}
                        style={f.semaine_max === 4 ? { background: "rgba(59,130,246,0.08)", fontWeight: 600 } : {}}>
                      <td>Semaine {f.semaine_max as number}</td>
                      <td>{((f.gradient_boosting as Record<string, number>)?.auc ?? 0).toFixed(4)}</td>
                      <td>{((f.logreg as Record<string, number>)?.auc ?? 0).toFixed(4)}</td>
                      <td>{((f.random_forest as Record<string, number>)?.auc ?? 0).toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p style={{ fontSize: "0.85em", color: "var(--texte-att-2)", marginTop: 8 }}>
              La fenêtre actuelle (semaine 4, surlignée) est le compromis entre précocité et performance.
            </p>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>Équité du modèle</h3>
            {Object.entries(
              (req.donnees.equite?.ecarts_auc_max ?? {}) as Record<string, number>
            ).map(([dim, ecart]) => (
              <p key={dim} style={{ fontSize: "0.9em" }}>
                <strong>{dim} :</strong> écart AUC max = {ecart.toFixed(4)}
                {ecart > 0.05 && (
                  <span style={{ color: "var(--ambre)", fontWeight: 600 }}>
                    {" "}⚠ Écart notable (&gt; 0.05) — à surveiller
                  </span>
                )}
              </p>
            ))}
            <p style={{ fontSize: "0.88em", color: "var(--texte-att-2)" }}>
              Écart notable sur la tranche d'âge 55+ (n=42, AUC~0.74 vs 0.83). Résultat cohérent
              avec la faible représentation de cette tranche dans OULAD.
            </p>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>Principales raisons du score (niveau global)</h3>
            <ul style={{ color: "var(--texte)", lineHeight: 1.8 }}>
              {(req.donnees.explicabilite?.top3_raisons_francais ?? []).map((r: string, i: number) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
            <p style={{ fontSize: "0.88em", color: "var(--texte-att-2)" }}>
              Méthode : {req.donnees.explicabilite?.methode ?? "—"}
            </p>
          </section>

          <section style={{ marginBottom: 24 }}>
            <h3>Limites connues</h3>
            <ul style={{ fontSize: "0.9em", lineHeight: 1.8, color: "var(--texte)" }}>
              <li>Données OULAD uniquement (Open University, Royaume-Uni, 2013-2014) — généralisation non garantie.</li>
              <li>Fenêtre de 4 semaines : signaux très précoces peuvent manquer pour certains modules.</li>
              <li>Étudiants de 55 ans et plus sous-représentés (n=42 en test) : AUC plus faible.</li>
              <li>Pas de données de contexte (difficultés financières, santé).</li>
              <li>Le score est une probabilité historique, pas une prédiction individuelle certaine.</li>
              <li>Calibration : gain isotonique insuffisant (Δ Brier &lt; 0.005).</li>
            </ul>
          </section>

          <section>
            <h3>Usages prévus et interdits</h3>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, fontSize: "0.9em" }}>
              <div style={{
                background: "rgba(34,197,94,0.08)",
                border: "1px solid rgba(34,197,94,0.2)",
                padding: 14, borderRadius: 8
              }}>
                <strong style={{ color: "var(--vert)" }}>Usages prévus ✓</strong>
                <ul style={{ marginTop: 8, color: "var(--texte)", lineHeight: 1.8 }}>
                  <li>Prioriser les étudiants à contacter en début de module</li>
                  <li>Aider les tuteurs à concentrer leur attention</li>
                  <li>Repérer les modules à risque structurellement élevé</li>
                </ul>
              </div>
              <div style={{
                background: "rgba(239,68,68,0.08)",
                border: "1px solid rgba(239,68,68,0.2)",
                padding: 14, borderRadius: 8
              }}>
                <strong style={{ color: "var(--rouge)" }}>Usages interdits ✗</strong>
                <ul style={{ marginTop: 8, color: "var(--texte)", lineHeight: 1.8 }}>
                  <li>Décision automatique d'exclusion ou de sanction</li>
                  <li>Communication du score à l'étudiant sans accompagnement</li>
                  <li>Remplacement du jugement pédagogique humain</li>
                </ul>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
