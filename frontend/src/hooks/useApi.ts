import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../api/client";

interface EtatApi<T> {
  donnees: T | null;
  chargement: boolean;
  erreur: string | null;
  recharger: () => void;
}

export function useApi<T>(appel: () => Promise<T>, deps: unknown[]): EtatApi<T> {
  const [donnees, setDonnees] = useState<T | null>(null);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState<string | null>(null);
  const [cle, setCle] = useState(0);

  const executer = useCallback(() => {
    let annule = false;
    setChargement(true);
    setErreur(null);
    appel()
      .then((resultat) => {
        if (!annule) setDonnees(resultat);
      })
      .catch((e) => {
        if (!annule) setErreur(e instanceof ApiError ? e.message : "Erreur inattendue.");
      })
      .finally(() => {
        if (!annule) setChargement(false);
      });
    return () => {
      annule = true;
    };
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => executer(), [executer, cle]);

  return { donnees, chargement, erreur, recharger: () => setCle((c) => c + 1) };
}
