const POWERBI_EMBED_URL =
  "https://app.powerbi.com/reportEmbed?reportId=48ccc17d-23b2-40c5-a0c4-19bd220116db&autoAuth=true&ctid=f93d5f40-88c0-4650-b8f2-cc4ec3ef6a10";

const CAPTURES = [
  { fichier: "01_vue_ensemble.jpg", titre: "Vue d'ensemble" },
  { fichier: "02_reussite_abandon.jpg", titre: "Réussite et abandon" },
  { fichier: "03_engagement.jpg", titre: "Engagement" },
  { fichier: "04_evaluations.jpg", titre: "Évaluations" },
];

export default function Analytics() {
  return (
    <div>
      <h2>Analytique</h2>
      <p className="sous-titre">Tableaux de bord Power BI (4 pages, 17 mesures DAX) sur l'entrepôt OULAD.</p>

      <div className="carte" style={{ marginBottom: 24 }}>
        <iframe
          title="OuladBI"
          src={POWERBI_EMBED_URL}
          style={{ width: "100%", height: "70vh", border: "none", borderRadius: 8 }}
          allowFullScreen
        />
      </div>

      <h3 style={{ marginBottom: 12 }}>Captures des 4 pages</h3>
      <div className="grille-2">
        {CAPTURES.map((c) => (
          <div className="carte" key={c.fichier}>
            <h3>{c.titre}</h3>
            <img src={`/powerbi/${c.fichier}`} alt={c.titre} style={{ width: "100%", borderRadius: 6 }} />
          </div>
        ))}
      </div>
    </div>
  );
}
