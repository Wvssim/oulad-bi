export interface KPI {
  nb_etudiants: number;
  nb_inscriptions: number;
  taux_reussite: number;
  taux_abandon: number;
  taux_echec: number;
  repartition_resultats: Record<string, number>;
}

export interface ReussiteAbandonParModule {
  id_module_presentation: number;
  code_module: string;
  code_presentation: string;
  annee: number;
  nb_inscriptions: number;
  taux_reussite: number;
  taux_abandon: number;
  taux_echec: number;
}

export interface ModuleOut {
  id_module_presentation: number;
  code_module: string;
  code_presentation: string;
  annee: number;
  periode: string;
  mois_debut: string | null;
  longueur_presentation_jours: number;
}

export interface Inscription {
  id_resultat: number;
  id_etudiant: number;
  id_module_presentation: number;
  code_module: string;
  code_presentation: string;
  annee: number;
  genre: string;
  resultat_final: string;
  nb_tentatives_precedentes: number;
  credits_etudies: number;
  risk_score: number;
}

export interface EtudiantListe {
  items: Inscription[];
  total: number;
  page: number;
  taille_page: number;
}

export interface EngagementSemaine {
  semaine: number;
  total_clics: number;
  nb_evenements: number;
}

export type StatutIntervention = "ouverte" | "en_cours" | "cloturee";
export type ResultatSuivi = "joint" | "non_joint" | "amelioration_constatee" | "sans_suite" | null;

export interface Intervention {
  id: number;
  id_etudiant: number;
  id_module_presentation: number | null;
  type: string;
  note: string;
  statut: StatutIntervention;
  resultat_suivi: ResultatSuivi;
  cree_le: string;
  maj_le: string;
}

export interface EtudiantDetail {
  id_etudiant: number;
  genre: string;
  situation_handicap: string;
  inscriptions: Inscription[];
  engagement: EngagementSemaine[];
  interventions: Intervention[];
}

export interface InterventionCreate {
  id_etudiant: number;
  id_module_presentation?: number | null;
  type: string;
  note?: string;
  statut?: StatutIntervention;
  resultat_suivi?: ResultatSuivi;
}

export interface InterventionUpdate {
  type?: string;
  note?: string;
  statut?: StatutIntervention;
  resultat_suivi?: ResultatSuivi;
}

export interface PredictResponse {
  id_etudiant: number;
  id_module_presentation: number;
  risk_score: number;
  source: string;
  raisons: string[];
  version_modele: string;
  fenetre: string;
}

export interface InterventionSynthese {
  total: number;
  par_statut: Record<string, number>;
  par_resultat_suivi: Record<string, number>;
}
