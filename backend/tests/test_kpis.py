"""KPI contre les valeurs de reference verifiees sur le vrai DWH (voir README)."""

from __future__ import annotations


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_kpis_valeurs_reference(client):
    r = client.get("/kpis")
    assert r.status_code == 200
    data = r.json()
    assert data["nb_etudiants"] == 28785
    assert data["nb_inscriptions"] == 32593
    assert round(data["taux_reussite"] * 100, 2) == 47.2
    assert round(data["taux_abandon"] * 100, 2) == 31.16
    assert round(data["taux_echec"] * 100, 2) == 21.64
    assert data["repartition_resultats"] == {
        "Pass": 12361,
        "Withdrawn": 10156,
        "Fail": 7052,
        "Distinction": 3024,
    }


def test_kpis_filtre_module_inexistant(client):
    r = client.get("/kpis", params={"code_module": "ZZZ"})
    assert r.status_code == 200
    data = r.json()
    assert data["nb_inscriptions"] == 0
    assert data["taux_reussite"] == 0.0


def test_kpis_par_module(client):
    r = client.get("/kpis/par-module")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 22  # dim_module compte 22 presentations
    total_inscriptions = sum(m["nb_inscriptions"] for m in data)
    assert total_inscriptions == 32593


def test_modules(client):
    r = client.get("/modules")
    assert r.status_code == 200
    assert len(r.json()) == 22
