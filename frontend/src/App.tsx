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

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/etudiants" element={<Students />} />
        <Route path="/a-risque" element={<AtRisk />} />
        <Route path="/etudiants/:id" element={<StudentDetail />} />
        <Route path="/interventions" element={<Interventions />} />
        <Route path="/analytique" element={<Analytics />} />
        <Route path="/modele" element={<Modele />} />
        <Route path="/transparence" element={<Transparence />} />
      </Route>
    </Routes>
  );
}
