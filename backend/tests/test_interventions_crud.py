from __future__ import annotations


def test_crud_intervention(client):
    # CREATE
    r = client.post(
        "/interventions",
        json={"id_etudiant": 11391, "id_module_presentation": 1, "type": "appel", "note": "premier contact"},
    )
    assert r.status_code == 201
    intervention = r.json()
    assert intervention["statut"] == "ouverte"
    iid = intervention["id"]

    # READ (liste filtree)
    r = client.get("/interventions", params={"id_etudiant": 11391})
    assert r.status_code == 200
    assert any(i["id"] == iid for i in r.json())

    # UPDATE
    r = client.put(f"/interventions/{iid}", json={"statut": "en_cours", "note": "relance"})
    assert r.status_code == 200
    assert r.json()["statut"] == "en_cours"
    assert r.json()["note"] == "relance"

    # UPDATE avec statut invalide -> 400
    r = client.put(f"/interventions/{iid}", json={"statut": "inconnu"})
    assert r.status_code == 400

    # DELETE
    r = client.delete(f"/interventions/{iid}")
    assert r.status_code == 204

    # DELETE deja supprime -> 404
    r = client.delete(f"/interventions/{iid}")
    assert r.status_code == 404


def test_creation_statut_invalide_rejetee(client):
    r = client.post("/interventions", json={"id_etudiant": 11391, "type": "appel", "statut": "inconnu"})
    assert r.status_code == 400


def test_intervention_apparait_dans_fiche_etudiant(client):
    r = client.post("/interventions", json={"id_etudiant": 11391, "type": "email", "note": "suivi"})
    assert r.status_code == 201

    r = client.get("/etudiants/11391")
    assert r.status_code == 200
    notes = [i["note"] for i in r.json()["interventions"]]
    assert "suivi" in notes
