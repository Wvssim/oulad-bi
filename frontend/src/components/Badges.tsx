const CLASSE_RESULTAT: Record<string, string> = {
  Pass: "badge-pass",
  Distinction: "badge-distinction",
  Fail: "badge-fail",
  Withdrawn: "badge-withdrawn",
};

const LIBELLE_RESULTAT: Record<string, string> = {
  Pass: "Réussite",
  Distinction: "Distinction",
  Fail: "Échec",
  Withdrawn: "Abandon",
};

export function BadgeResultat({ resultat }: { resultat: string }) {
  return (
    <span className={`badge ${CLASSE_RESULTAT[resultat] ?? ""}`}>
      {LIBELLE_RESULTAT[resultat] ?? resultat}
    </span>
  );
}

const LIBELLE_STATUT: Record<string, string> = {
  ouverte: "Ouverte",
  Ouverte: "Ouverte",
  en_cours: "En cours",
  in_progress: "En cours",
  cloturee: "Clôturée",
  closed: "Clôturée",
  cloturée: "Clôturée",
};

const CLASSE_STATUT: Record<string, string> = {
  ouverte: "ouverte", Ouverte: "ouverte",
  en_cours: "en_cours", in_progress: "en_cours",
  cloturee: "cloturee", closed: "cloturee", cloturée: "cloturee",
};

export function BadgeStatut({ statut }: { statut: string }) {
  const cls = CLASSE_STATUT[statut] ?? statut;
  return <span className={`badge badge-${cls}`}>{LIBELLE_STATUT[statut] ?? statut}</span>;
}

function couleurRisque(score: number): string {
  if (score >= 0.7) return "#ef4444";
  if (score >= 0.4) return "#f5a524";
  return "#22c55e";
}

export function PastilleRisque({ score }: { score: number }) {
  return (
    <span className="pastille-risque">
      <span className="point" style={{ background: couleurRisque(score) }} />
      {(score * 100).toFixed(0)} %
    </span>
  );
}
