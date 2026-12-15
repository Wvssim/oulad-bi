import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Students from "./pages/Students";
import AtRisk from "./pages/AtRisk";
import StudentDetail from "./pages/StudentDetail";
import Interventions from "./pages/Interventions";
import Analytics from "./pages/Analytics";
import Modele from "./pages/Modele";
import Transparence from "./pages/Transparence";
import Score from "./pages/Score";
import ImporterCohorte from "./pages/ImporterCohorte";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Pages principales (menu v9) */}
        <Route path="/" element={<Dashboard />} />
        <Route path="/priorites" element={<Modele />} />
        <Route path="/score" element={<Score />} />
        <Route path="/cohorte" element={<ImporterCohorte />} />

        {/* Pages accessibles en mode complet (masquées en VITE_MODE_DEMO=lecture) */}
        <Route path="/etudiants" element={<Students />} />
        <Route path="/a-risque" element={<AtRisk />} />
        <Route path="/etudiants/:id" element={<StudentDetail />} />
        <Route path="/interventions" element={<Interventions />} />
        <Route path="/analytique" element={<Analytics />} />

        {/* Routes historiques conservées */}
        <Route path="/modele" element={<Modele />} />
        <Route path="/transparence" element={<Transparence />} />
      </Route>
    </Routes>
  );
}
