from __future__ import annotations


def test_predict_contrat(client):
    r = client.post("/predict", json={"id_etudiant": 11391, "id_module_presentation": 1})
    assert r.status_code == 200
    data = r.json()
    assert data["id_etudiant"] == 11391
    assert data["id_module_presentation"] == 1
    assert 0.0 <= data["risk_score"] <= 1.0
    assert data["source"] in {"heuristique", "modele"}


def test_predict_inscription_introuvable(client):
    r = client.post("/predict", json={"id_etudiant": 1, "id_module_presentation": 999999})
    assert r.status_code == 404


def test_etudiants_filtre_risque_min(client):
    r = client.get("/etudiants", params={"risque_min": 0.7, "taille_page": 5})
    assert r.status_code == 200
    data = r.json()
    assert all(item["risk_score"] >= 0.7 for item in data["items"])


def test_etudiants_tri_risque_decroissant(client):
    r = client.get("/etudiants", params={"tri": "-risque", "taille_page": 10})
    assert r.status_code == 200
    scores = [item["risk_score"] for item in r.json()["items"]]
    assert scores == sorted(scores, reverse=True)
