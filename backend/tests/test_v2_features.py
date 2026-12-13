"""Tests des nouvelles fonctionnalites v2 : raisons, resultat_suivi, synthese, metriques modele."""

from __future__ import annotations


def test_predict_retourne_raisons(client):
    r = client.post("/predict", json={"id_etudiant": 11391, "id_module_presentation": 1})
    assert r.status_code == 200
    data = r.json()
    assert "raisons" in data
    assert isinstance(data["raisons"], list)
    assert len(data["raisons"]) >= 1
    assert all(isinstance(r, str) for r in data["raisons"])


def test_predict_retourne_version_et_fenetre(client):
    r = client.post("/predict", json={"id_etudiant": 11391, "id_module_presentation": 1})
    assert r.status_code == 200
    data = r.json()
    assert "version_modele" in data
    assert "fenetre" in data
    assert isinstance(data["version_modele"], str)
    assert isinstance(data["fenetre"], str)


def test_intervention_avec_resultat_suivi(client):
    # Creation avec resultat_suivi
    r = client.post(
        "/interventions",
        json={
            "id_etudiant": 11391,
            "type": "appel",
            "note": "Test v2",
            "statut": "ouverte",
            "resultat_suivi": "joint",
        },
    )
    assert r.status_code == 201
    data = r.json()
    assert data["resultat_suivi"] == "joint"
    intervention_id = data["id"]

    # Mise a jour du resultat_suivi
    r2 = client.put(
        f"/interventions/{intervention_id}",
        json={"resultat_suivi": "amelioration_constatee", "statut": "cloturee"},
    )
    assert r2.status_code == 200
    assert r2.json()["resultat_suivi"] == "amelioration_constatee"
    assert r2.json()["statut"] == "cloturee"

    # Nettoyage
    client.delete(f"/interventions/{intervention_id}")


def test_intervention_resultat_suivi_invalide_rejete(client):
    r = client.post(
        "/interventions",
        json={"id_etudiant": 11391, "type": "appel", "resultat_suivi": "valeur_inconnue"},
    )
    assert r.status_code == 400


def test_synthese_interventions(client):
    # Creer quelques interventions
    ids = []
    for t in ("appel", "email"):
        r = client.post(
            "/interventions",
            json={"id_etudiant": 11391, "type": t, "statut": "ouverte"},
        )
        assert r.status_code == 201
        ids.append(r.json()["id"])

    r = client.get("/interventions/synthese")
    assert r.status_code == 200
    data = r.json()
    assert "total" in data
    assert "par_statut" in data
    assert "par_resultat_suivi" in data
    assert data["total"] >= 2

    # Nettoyage
    for i in ids:
        client.delete(f"/interventions/{i}")


def test_metriques_modele_disponibles(client):
    r = client.get("/modele/metriques")
    assert r.status_code == 200
    data = r.json()
    assert data["disponible"] is True
    assert "modele_retenu" in data
    assert "split_aleatoire" in data
    assert "split_temporel" in data
    assert "equite" in data


def test_metriques_modele_contient_fenetres_alerte(client):
    r = client.get("/modele/metriques")
    assert r.status_code == 200
    data = r.json()
    assert "fenetres_alerte" in data
    fenetres = data["fenetres_alerte"]
    assert len(fenetres) == 4
    semaines = [f["semaine_max"] for f in fenetres]
    assert semaines == [2, 4, 6, 8]


def test_etudiants_seuil_reglable(client):
    for seuil in (0.3, 0.5, 0.8):
        r = client.get("/etudiants", params={"risque_min": seuil, "taille_page": 10})
        assert r.status_code == 200
        data = r.json()
        assert all(item["risk_score"] >= seuil for item in data["items"])
