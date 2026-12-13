export function Chargement({ libelle = "Chargement en cours…" }: { libelle?: string }) {
  return <div className="etat-chargement">{libelle}</div>;
}

export function Erreur({ message }: { message: string }) {
  return <div className="etat-erreur">⚠ {message}</div>;
}

export function Vide({ message = "Aucune donnée à afficher." }: { message?: string }) {
  return <div className="etat-vide">{message}</div>;
}
