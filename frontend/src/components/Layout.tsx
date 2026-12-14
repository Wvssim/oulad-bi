import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

const LIENS = [
  {
    vers: "/",
    libelle: "Tableau de bord",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <rect x="1" y="1" width="6" height="6" rx="1.5" />
        <rect x="9" y="1" width="6" height="6" rx="1.5" />
        <rect x="1" y="9" width="6" height="6" rx="1.5" />
        <rect x="9" y="9" width="6" height="6" rx="1.5" />
      </svg>
    ),
  },
  {
    vers: "/etudiants",
    libelle: "Étudiants",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <circle cx="8" cy="5" r="3" />
        <path d="M2 14c0-3.314 2.686-5 6-5s6 1.686 6 5" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    vers: "/a-risque",
    libelle: "À risque",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <path d="M8 2l5.5 11H2.5L8 2z" strokeLinejoin="round" />
        <path d="M8 7v3" strokeLinecap="round" />
        <circle cx="8" cy="11.5" r="0.5" fill="currentColor" />
      </svg>
    ),
  },
  {
    vers: "/interventions",
    libelle: "Interventions",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <path d="M2 3h12v8H9l-3 2.5V11H2V3z" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    vers: "/analytique",
    libelle: "Analytique",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <path d="M2 12l4-4 3 3 5-6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    vers: "/modele",
    libelle: "Modèle ML",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <circle cx="4" cy="8" r="2" />
        <circle cx="12" cy="4" r="2" />
        <circle cx="12" cy="12" r="2" />
        <path d="M6 7.5l4-2.5M6 8.5l4 2.5" />
      </svg>
    ),
  },
  {
    vers: "/transparence",
    libelle: "Transparence",
    icone: (
      <svg className="nav-icone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
        <circle cx="8" cy="8" r="6" />
        <path d="M8 5v1" strokeLinecap="round" />
        <path d="M8 8v4" strokeLinecap="round" />
      </svg>
    ),
  },
];

function LogoIcone() {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" width="22" height="22" className="logo-svg">
      {/* graduation cap (mortarboard) */}
      <polygon points="10,2.5 1,7 10,11.5 19,7" opacity="0.95" />
      <path
        d="M5.5 9 V14 C5.5 15.9 7.5 17.5 10 17.5 C12.5 17.5 14.5 15.9 14.5 14 V9"
        fill="currentColor"
        opacity="0.55"
      />
      <line x1="17.5" y1="7" x2="17.5" y2="12.5" stroke="currentColor" strokeWidth="1.5" fill="none" opacity="0.5" />
      <circle cx="17.5" cy="13.5" r="1" opacity="0.45" />
    </svg>
  );
}

function SoleilIcone() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" width="17" height="17" strokeLinecap="round">
      <circle cx="10" cy="10" r="3.5" />
      <line x1="10" y1="1.5" x2="10" y2="3.5" />
      <line x1="10" y1="16.5" x2="10" y2="18.5" />
      <line x1="1.5" y1="10" x2="3.5" y2="10" />
      <line x1="16.5" y1="10" x2="18.5" y2="10" />
      <line x1="4.1" y1="4.1" x2="5.5" y2="5.5" />
      <line x1="14.5" y1="14.5" x2="15.9" y2="15.9" />
      <line x1="15.9" y1="4.1" x2="14.5" y2="5.5" />
      <line x1="5.5" y1="14.5" x2="4.1" y2="15.9" />
    </svg>
  );
}

function LuneIcone() {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" width="17" height="17">
      <path d="M17.5 12.5A7.5 7.5 0 0 1 7.5 2.5a7.5 7.5 0 1 0 10 10z" opacity="0.85" />
    </svg>
  );
}

export default function Layout() {
  const [ouvert, setOuvert] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    const saved = localStorage.getItem("theme") as "dark" | "light" | null;
    const initial = saved ?? "dark";
    document.documentElement.setAttribute("data-theme", initial);
    return initial;
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
  }, [theme]);

  return (
    <div className="app-shell">
      <aside className={`barre-laterale ${ouvert ? "ouverte" : ""}`}>
        {/* Logo */}
        <div className="logo">
          <LogoIcone />
          <div className="logo-textes">
            <span className="logo-nom">OULAD</span>
            <span className="logo-badge">BI</span>
          </div>
          <button
            className="btn-theme"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            aria-label="Changer le thème"
          >
            {theme === "dark" ? <SoleilIcone /> : <LuneIcone />}
          </button>
        </div>

        {/* Bouton hamburger mobile */}
        <button
          className="barre-mobile"
          onClick={() => setOuvert((o) => !o)}
          aria-label="Ouvrir le menu"
        >
          ☰
        </button>

        {/* Navigation */}
        <nav className="nav-principale" onClick={() => setOuvert(false)}>
          {LIENS.map((lien) => (
            <NavLink
              key={lien.vers}
              to={lien.vers}
              className={({ isActive }) => (isActive ? "actif" : "")}
              end={lien.vers === "/"}
            >
              {lien.icone}
              {lien.libelle}
            </NavLink>
          ))}
        </nav>

        {/* Footer sidebar */}
        <div className="sidebar-footer">
          <div>EMSI Casablanca · DDSI</div>
          <div>OULAD 2013 – 2014</div>
        </div>
      </aside>

      <main className="contenu">
        <Outlet />
      </main>
    </div>
  );
}
