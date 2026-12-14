import type {
  EtudiantDetail,
  EtudiantListe,
  Intervention,
  InterventionCreate,
  InterventionSynthese,
  InterventionUpdate,
  KPI,
  ModuleOut,
  PredictResponse,
  ReussiteAbandonParModule,
} from "../types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function requete<T>(chemin: string, options?: RequestInit): Promise<T> {
  let reponse: Response;
  try {
    reponse = await fetch(`${API_URL}${chemin}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new ApiError(0, "Impossible de contacter l'API. Vérifiez votre connexion ou réessayez plus tard.");
  }

  if (!reponse.ok) {
    let detail = reponse.statusText;
    try {
      const corps = await reponse.json();
      detail = corps.detail ?? detail;
    } catch {
      // corps non JSON
    }
    throw new ApiError(reponse.status, detail);
  }

  if (reponse.status === 204) return undefined as T;
  return reponse.json() as Promise<T>;
}

function versParametres(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [cle, valeur] of Object.entries(params)) {
    if (valeur !== undefined && valeur !== null && valeur !== "") sp.set(cle, String(valeur));
  }
  const chaine = sp.toString();
  return chaine ? `?${chaine}` : "";
}

export const api = {
  sante: () => requete<{ status: string }>("/health"),

  kpis: (filtres: { code_module?: string; annee?: number } = {}) =>
    requete<KPI>(`/kpis${versParametres(filtres)}`),

  kpisParModule: (filtres: { annee?: number } = {}) =>
    requete<ReussiteAbandonParModule[]>(`/kpis/par-module${versParametres(filtres)}`),

  modules: () => requete<ModuleOut[]>("/modules"),

  etudiants: (filtres: {
    page?: number;
    taille_page?: number;
    code_module?: string;
    resultat_final?: string;
    risque_min?: number;
    tri?: string;
  } = {}) => requete<EtudiantListe>(`/etudiants${versParametres(filtres)}`),

  etudiant: (idEtudiant: number) => requete<EtudiantDetail>(`/etudiants/${idEtudiant}`),

  interventions: (idEtudiant?: number) =>
    requete<Intervention[]>(`/interventions${versParametres({ id_etudiant: idEtudiant })}`),

  syntheseInterventions: () =>
    requete<InterventionSynthese>("/interventions/synthese"),

  creerIntervention: (payload: InterventionCreate) =>
    requete<Intervention>("/interventions", { method: "POST", body: JSON.stringify(payload) }),

  majIntervention: (id: number, payload: InterventionUpdate) =>
    requete<Intervention>(`/interventions/${id}`, { method: "PUT", body: JSON.stringify(payload) }),

  supprimerIntervention: (id: number) =>
    requete<void>(`/interventions/${id}`, { method: "DELETE" }),

  predire: (idEtudiant: number, idModulePresentation: number) =>
    requete<PredictResponse>("/predict", {
      method: "POST",
      body: JSON.stringify({ id_etudiant: idEtudiant, id_module_presentation: idModulePresentation }),
    }),

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  metriquesModele: () => requete<any>("/modele/metriques"),

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  fileAction: (seuil: number, capacite: number) =>
    requete<any>(`/file-action${versParametres({ seuil, capacite })}`),

  fileActionCsvUrl: (seuil: number, capacite: number) =>
    `${API_URL}/file-action/export.csv${versParametres({ seuil, capacite })}`,
};
