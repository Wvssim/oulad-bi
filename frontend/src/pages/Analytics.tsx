const CAPTURES = [
  { fichier: "01_vue_ensemble.jpg", titre: "Vue d'ensemble" },
  { fichier: "02_reussite_abandon.jpg", titre: "Réussite et abandon" },
  { fichier: "03_engagement.jpg", titre: "Engagement" },
  { fichier: "04_evaluations.jpg", titre: "Évaluations" },
];

const POWERBI_URL =
  "https://app.powerbi.com/groups/me/reports/48ccc17d-23b2-40c5-a0c4-19bd220116db";

export default function Analytics() {
  const embedUrl = import.meta.env.VITE_POWERBI_EMBED_URL;

  return (
    <div>
      <h2>Analytique</h2>
      <p className="sous-titre">Tableaux de bord Power BI (4 pages, 17 mesures DAX) sur l'entrepôt OULAD.</p>

      {embedUrl ? (
        <div className="carte">
          <iframe
            title="Power BI OULAD"
            src={embedUrl}
            style={{ width: "100%", height: "70vh", border: "none", borderRadius: 8 }}
            allowFullScreen
          />
        </div>
      ) : (
        <>
          <div className="boite-info" style={{ marginBottom: 20, display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
            <span>
              Le rapport interactif est disponible sur <strong>Power BI Service</strong> (connexion EMSI requise).
              Les captures ci-dessous montrent les 4 pages du tableau de bord.
            </span>
            <a
              href={POWERBI_URL}
              target="_blank"
              rel="noopener noreferrer"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 8,
                padding: "8px 16px",
                background: "#f2c811",
                color: "#000",
                borderRadius: 6,
                fontWeight: 600,
                fontSize: "0.9em",
                textDecoration: "none",
                whiteSpace: "nowrap",
              }}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M21 3H3c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 16H3V5h18v14zM7 10h2v7H7zm4-3h2v10h-2zm4 6h2v4h-2z"/>
              </svg>
              Ouvrir dans Power BI
            </a>
          </div>
          <div className="grille-2">
            {CAPTURES.map((c) => (
              <div className="carte" key={c.fichier}>
                <h3>{c.titre}</h3>
                <img src={`/powerbi/${c.fichier}`} alt={c.titre} style={{ width: "100%", borderRadius: 6 }} />
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
