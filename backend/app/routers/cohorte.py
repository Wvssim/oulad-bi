"""Endpoint POST /cohorte/scorer — scoring d'une cohorte importée en CSV.

Schéma d'entrée (même format que le snapshot d'inscriptions) :
  Colonnes obligatoires : id_etudiant, genre, region, highest_education,
    imd_band, age_band, nb_tentatives_precedentes, credits_etudies
  Colonnes optionnelles (NaN = absence signalée au modèle) :
    id_module_presentation, code_module, code_presentation,
    total_clics_total, nb_semaines_actives, nb_soumissions, score_moyen, taux_retard

Limite : 5 Mo. Pas d'écriture sur disque.
"""
from __future__ import annotations

import csv
import io

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.data_loader import get_store
from app.ml_features import construire_matrice_features
from app.risk import raisons_par_inscription

router = APIRouter(tags=["cohorte"])

TAILLE_MAX_OCTETS = 5 * 1024 * 1024  # 5 Mo

COLONNES_REQUISES = {
    "id_etudiant",
    "genre",
    "region",
    "highest_education",
    "imd_band",
    "age_band",
    "nb_tentatives_precedentes",
    "credits_etudies",
}

COLONNES_OPTIONNELLES = {
    "id_module_presentation",
    "code_module",
    "code_presentation",
    "total_clics_total",
    "nb_semaines_actives",
    "nb_soumissions",
    "score_moyen",
    "taux_retard",
}


def _scorer_cohorte(df: pd.DataFrame) -> list[dict]:
    """Applique le modèle déployé (ou heuristique si absent) à un DataFrame."""
    store = get_store()
    if store is None:
        raise HTTPException(status_code=503, detail="Données non chargées.")

    # Colonnes optionnelles manquantes → NaN
    for col in COLONNES_OPTIONNELLES - {"id_module_presentation", "code_module", "code_presentation"}:
        if col not in df.columns:
            df[col] = np.nan

    import joblib
    from app.config import MODEL_PATH
    from app.risk import risque_heuristique

    bundle = None
    source = "heuristique"
    if MODEL_PATH.exists():
        try:
            bundle = joblib.load(MODEL_PATH)
        except Exception:
            bundle = None

    if bundle is not None:
        try:
            X = construire_matrice_features(df, bundle["feature_columns"])
            scores = bundle["model"].predict_proba(X)[:, 1]
            source = "modele"
        except Exception:
            scores = risque_heuristique(df).values
    else:
        scores = risque_heuristique(df).values

    df = df.copy()
    df["risk_score"] = scores

    resultats = []
    for _, row in df.sort_values("risk_score", ascending=False).iterrows():
        raisons = raisons_par_inscription(row, n_top=3)
        resultats.append(
            {
                "id_etudiant": int(row["id_etudiant"]),
                "id_module_presentation": (
                    int(row["id_module_presentation"])
                    if "id_module_presentation" in row and not pd.isna(row.get("id_module_presentation"))
                    else None
                ),
                "code_module": str(row.get("code_module", "")) if "code_module" in row else "",
                "code_presentation": str(row.get("code_presentation", "")) if "code_presentation" in row else "",
                "risk_score": round(float(row["risk_score"]), 4),
                "source": source,
                "raisons": raisons,
            }
        )
    return resultats


@router.post("/cohorte/scorer")
async def scorer_cohorte(fichier: UploadFile) -> dict:
    """Score une cohorte depuis un CSV.

    - Taille max : 5 Mo
    - Colonnes obligatoires : id_etudiant, genre, region, highest_education,
      imd_band, age_band, nb_tentatives_precedentes, credits_etudies
    - Renvoie la liste triée par risque décroissant avec score et 3 raisons.
    """
    contenu = await fichier.read()

    if len(contenu) > TAILLE_MAX_OCTETS:
        raise HTTPException(
            status_code=413,
            detail=f"Fichier trop volumineux ({len(contenu) // 1024} Ko). Limite : 5 Mo.",
        )

    if len(contenu) == 0:
        raise HTTPException(status_code=422, detail="Le fichier est vide.")

    try:
        texte = contenu.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(texte))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Impossible de lire le CSV : {e}")

    if df.empty:
        raise HTTPException(status_code=422, detail="Le fichier ne contient aucune ligne de données.")

    colonnes_manquantes = COLONNES_REQUISES - set(df.columns)
    if colonnes_manquantes:
        manquantes_str = ", ".join(sorted(colonnes_manquantes))
        raise HTTPException(
            status_code=422,
            detail=(
                f"Colonnes obligatoires manquantes : {manquantes_str}. "
                f"Colonnes reçues : {', '.join(df.columns.tolist())}."
            ),
        )

    resultats = _scorer_cohorte(df)
    return {"n": len(resultats), "resultats": resultats}


@router.post("/cohorte/scorer/export.csv")
async def scorer_cohorte_csv(fichier: UploadFile) -> StreamingResponse:
    """Score une cohorte et renvoie le résultat en CSV téléchargeable."""
    contenu = await fichier.read()

    if len(contenu) > TAILLE_MAX_OCTETS:
        raise HTTPException(
            status_code=413,
            detail=f"Fichier trop volumineux ({len(contenu) // 1024} Ko). Limite : 5 Mo.",
        )

    if len(contenu) == 0:
        raise HTTPException(status_code=422, detail="Le fichier est vide.")

    try:
        texte = contenu.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(texte))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Impossible de lire le CSV : {e}")

    if df.empty:
        raise HTTPException(status_code=422, detail="Le fichier ne contient aucune ligne de données.")

    colonnes_manquantes = COLONNES_REQUISES - set(df.columns)
    if colonnes_manquantes:
        manquantes_str = ", ".join(sorted(colonnes_manquantes))
        raise HTTPException(
            status_code=422,
            detail=f"Colonnes obligatoires manquantes : {manquantes_str}.",
        )

    resultats = _scorer_cohorte(df)

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "rang",
            "id_etudiant",
            "id_module_presentation",
            "code_module",
            "code_presentation",
            "risk_score",
            "source",
            "raison_1",
            "raison_2",
            "raison_3",
        ],
    )
    writer.writeheader()
    for rang, item in enumerate(resultats, start=1):
        raisons = item["raisons"] + ["", "", ""]
        writer.writerow(
            {
                "rang": rang,
                "id_etudiant": item["id_etudiant"],
                "id_module_presentation": item["id_module_presentation"] or "",
                "code_module": item["code_module"],
                "code_presentation": item["code_presentation"],
                "risk_score": item["risk_score"],
                "source": item["source"],
                "raison_1": raisons[0],
                "raison_2": raisons[1],
                "raison_3": raisons[2],
            }
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=cohorte_scores.csv"},
    )
