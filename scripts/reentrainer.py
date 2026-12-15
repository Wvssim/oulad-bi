"""Réentraîne le modèle de prédiction d'abandon sur des données locales.

Usage :
    python scripts/reentrainer.py --donnees <dossier> [--sortie <dossier>]

Exemples :
    # Réentraîner sur les données de production (écrase model.joblib + metrics.json)
    python scripts/reentrainer.py --donnees backend/data/

    # Réentraîner sur de nouvelles données SANS écraser la production
    python scripts/reentrainer.py --donnees /tmp/nouvelles_donnees/ --sortie /tmp/sortie_test/

Schéma exact des CSV d'entrée (DWH — pas les fichiers OULAD bruts) :

  dim_etudiant.csv
    id_etudiant         int      identifiant étudiant unique
    genre               str      M / F
    situation_handicap  int      0 / 1

  dim_module.csv
    id_module_presentation   int
    code_module              str   p.ex. AAA, BBB, CCC
    code_presentation        str   p.ex. 2013J, 2014B
    longueur_presentation_jours  int
    annee                    int   2013 ou 2014
    periode                  str
    mois_debut               int

  fact_resultat.csv
    id_resultat              int
    id_etudiant              int
    id_module_presentation   int
    region                   str
    highest_education        str
    imd_band                 str   p.ex. 0-10%, 10-20%, …
    age_band                 str   p.ex. 0-35, 35-55, 55<=
    nb_tentatives_precedentes  int
    credits_etudies          int
    resultat_final           str   Withdrawn / Pass / Fail / Distinction
    jour_inscription         int
    jour_desinscription      int   peut être NaN
    a_abandonne              int   0 / 1

  fact_evaluation.csv
    id_fait_evaluation       int
    id_etudiant              int
    id_evaluation            int
    id_module_presentation   int
    jour_soumission          int
    score                    float
    banque_reponse           int
    en_retard                int   0 / 1

  agg_engagement_semaine.csv
    id_etudiant              int
    id_module_presentation   int
    semaine                  int
    nb_evenements            int
    total_clics              int
    nb_ressources_distinctes int

Sorties (sans --sortie, écrase les fichiers de production) :
    backend/ml/model.joblib
    backend/ml/metrics.json
    backend/ml/artifacts/*.png

Avec --sortie <dossier> :
    <dossier>/model.joblib
    <dossier>/metrics.json
    backend/ml/artifacts/*.png  (inchangé — figures non redirigées)

Référence AUC sur les données OULAD complètes :
    split aléatoire (GroupShuffleSplit 80/20, graine=42) : 0,8254
    split temporel  (entraîné 2013, testé 2014)         : 0,7914
Si vous utilisez un sous-ensemble ou des données différentes, l'AUC affichée
après entraînement peut différer : c'est normal. Le script ne lève pas d'erreur
dans ce cas ; il affiche l'AUC obtenue pour information.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# Encodage UTF-8 sur Windows (console cp1252 sinon)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[1]
SCRIPT_TRAIN = RACINE / "backend" / "ml" / "train_dropout_model_v2.py"
VENV_PYTHON = RACINE / ".venv" / "Scripts" / "python.exe"
VENV_PYTHON_UNIX = RACINE / ".venv" / "bin" / "python"

FICHIERS_REQUIS = [
    "dim_etudiant.csv",
    "dim_module.csv",
    "fact_resultat.csv",
    "fact_evaluation.csv",
    "agg_engagement_semaine.csv",
]

AUC_REF = {"aleatoire": 0.8254, "temporel": 0.7914}


def interpreteur() -> str:
    if VENV_PYTHON.exists():
        return str(VENV_PYTHON)
    if VENV_PYTHON_UNIX.exists():
        return str(VENV_PYTHON_UNIX)
    return sys.executable


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Réentraîne le modèle sur un dossier de données DWH OULAD.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--donnees",
        required=True,
        metavar="DOSSIER",
        help=(
            "Dossier contenant les 5 CSV DWH : dim_etudiant.csv, dim_module.csv, "
            "fact_resultat.csv, fact_evaluation.csv, agg_engagement_semaine.csv."
        ),
    )
    parser.add_argument(
        "--sortie",
        default=None,
        metavar="DOSSIER",
        help=(
            "Dossier de sortie pour model.joblib et metrics.json. "
            "Par défaut (absent) : écrase backend/ml/ en production. "
            "Utiliser --sortie pour tester sans toucher aux artefacts déployés."
        ),
    )
    args = parser.parse_args()

    # Validation du dossier de données
    dossier = Path(args.donnees).resolve()
    if not dossier.is_dir():
        print(f"[ERREUR] Dossier introuvable : {dossier}", file=sys.stderr)
        sys.exit(1)

    manquants = [f for f in FICHIERS_REQUIS if not (dossier / f).exists()]
    if manquants:
        print(
            f"[ERREUR] Fichiers manquants dans {dossier} :\n  " + "\n  ".join(manquants),
            file=sys.stderr,
        )
        sys.exit(1)

    # Préparation de l'env
    env = os.environ.copy()
    env["DATA_DIR"] = str(dossier)

    if args.sortie:
        sortie = Path(args.sortie).resolve()
        sortie.mkdir(parents=True, exist_ok=True)
        env["MODEL_PATH"] = str(sortie / "model.joblib")
        print(f"Mode securise : sortie vers {sortie} (production non ecrasee)")
    else:
        sortie = None
        print("Mode production : model.joblib et metrics.json seront ecrases.")

    print(f"Données : {dossier}")
    print(f"Script  : {SCRIPT_TRAIN}")
    print(f"Python  : {interpreteur()}")
    print("Lancement de l'entraînement…\n")

    resultat = subprocess.run(
        [interpreteur(), str(SCRIPT_TRAIN)],
        env=env,
        cwd=str(RACINE),
    )

    if resultat.returncode != 0:
        print("\n[ERREUR] L'entraînement a échoué.", file=sys.stderr)
        sys.exit(resultat.returncode)

    # Lire l'AUC depuis metrics.json et comparer a la reference
    if sortie:
        metrics_path = sortie / "metrics.json"
    else:
        metrics_path = RACINE / "backend" / "ml" / "metrics.json"

    auc_obtenu: dict = {}
    if metrics_path.exists():
        try:
            m = json.loads(metrics_path.read_text(encoding="utf-8"))
            # train_dropout_model_v2 stocke l'AUC dans split_aleatoire/temporel.resultats
            gb_al = m.get("split_aleatoire", {}).get("resultats", {}).get("gradient_boosting", {})
            gb_tp = m.get("split_temporel",  {}).get("resultats", {}).get("gradient_boosting", {})
            auc_obtenu = {
                "aleatoire": gb_al.get("auc"),
                "temporel":  gb_tp.get("auc"),
            }
        except Exception:
            pass

    print("\nEntrainement termine.")
    if sortie:
        print(f"  Modele    -> {sortie / 'model.joblib'}")
        print(f"  Metriques -> {sortie / 'metrics.json'}")
    else:
        print("  Modele    -> backend/ml/model.joblib")
        print("  Metriques -> backend/ml/metrics.json")
    print("  Figures   -> backend/ml/artifacts/")

    if auc_obtenu.get("aleatoire") or auc_obtenu.get("temporel"):
        print("\nAUC obtenues :")
        for split, auc in auc_obtenu.items():
            if auc is None:
                continue
            ref = AUC_REF.get(split)
            match = " OK (egal reference)" if auc == ref else f" (reference : {ref})"
            print(f"  {split:12s} : {auc:.4f}{match}")
    else:
        print("\n(AUC non trouvee dans metrics.json -- verifier la structure de sortie.)")


if __name__ == "__main__":
    main()
