"""Tests de l'endpoint POST /cohorte/scorer."""
from __future__ import annotations

import io
import csv
from pathlib import Path


EXEMPLE_CSV = Path(__file__).resolve().parents[2] / "data" / "exemple_cohorte.csv"

COLONNES_REQUISES = [
    "id_etudiant", "genre", "region", "highest_education",
    "imd_band", "age_band", "nb_tentatives_precedentes", "credits_etudies",
]


def _csv_bytes(colonnes: list[str], lignes: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=colonnes, extrasaction="ignore")
    w.writeheader()
    for l in lignes:
        w.writerow(l)
    return buf.getvalue().encode("utf-8")


def _ligne_valide() -> dict:
    return {
        "id_etudiant": 11391,
        "genre": "M",
        "region": "East Anglian Region",
        "highest_education": "A Level or Equivalent",
        "imd_band": "30-40%",
        "age_band": "0-35",
        "nb_tentatives_precedentes": 0,
        "credits_etudies": 90,
        "total_clics_total": 150,
        "nb_semaines_actives": 3,
        "nb_soumissions": 2,
        "score_moyen": 65.0,
        "taux_retard": 0.0,
    }


def test_cohorte_fichier_valide(client):
    """Un CSV valide renvoie 200 avec une liste de résultats triée."""
    if not EXEMPLE_CSV.exists():
        import pytest; pytest.skip("exemple_cohorte.csv absent")

    with open(EXEMPLE_CSV, "rb") as f:
        contenu = f.read()

    r = client.post(
        "/cohorte/scorer",
        files={"fichier": ("exemple_cohorte.csv", contenu, "text/csv")},
    )
    assert r.status_code == 200
    data = r.json()
    assert "resultats" in data
    assert data["n"] == len(data["resultats"])
    assert data["n"] > 0
    # Triés par risque décroissant
    scores = [item["risk_score"] for item in data["resultats"]]
    assert scores == sorted(scores, reverse=True)
    # Chaque item a 3 raisons (ou moins si le profil est minimal)
    for item in data["resultats"]:
        assert 1 <= len(item["raisons"]) <= 3
        assert 0.0 <= item["risk_score"] <= 1.0


def test_cohorte_colonne_manquante(client):
    """Un CSV sans colonne obligatoire renvoie 422 avec message clair."""
    # Envoyer sans 'credits_etudies'
    ligne = _ligne_valide()
    del ligne["credits_etudies"]
    colonnes = [c for c in COLONNES_REQUISES if c != "credits_etudies"]
    contenu = _csv_bytes(colonnes, [ligne])

    r = client.post(
        "/cohorte/scorer",
        files={"fichier": ("test.csv", contenu, "text/csv")},
    )
    assert r.status_code == 422
    assert "credits_etudies" in r.json()["detail"].lower() or "manquante" in r.json()["detail"].lower()


def test_cohorte_fichier_vide(client):
    """Un CSV vide renvoie 422."""
    r = client.post(
        "/cohorte/scorer",
        files={"fichier": ("vide.csv", b"", "text/csv")},
    )
    assert r.status_code == 422


def test_cohorte_fichier_trop_gros(client):
    """Un fichier > 5 Mo renvoie 413."""
    gros = b"x" * (5 * 1024 * 1024 + 1)
    r = client.post(
        "/cohorte/scorer",
        files={"fichier": ("gros.csv", gros, "text/csv")},
    )
    assert r.status_code == 413


def test_cohorte_export_csv(client):
    """L'export CSV renvoie un fichier téléchargeable valide."""
    if not EXEMPLE_CSV.exists():
        import pytest; pytest.skip("exemple_cohorte.csv absent")

    with open(EXEMPLE_CSV, "rb") as f:
        contenu = f.read()

    r = client.post(
        "/cohorte/scorer/export.csv",
        files={"fichier": ("exemple_cohorte.csv", contenu, "text/csv")},
    )
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type", "")
    lignes = [l for l in r.text.strip().splitlines() if l]
    assert lignes[0].startswith("rang")
    assert len(lignes) > 1
