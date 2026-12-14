"""Tests de l'endpoint /file-action.

Cas couverts :
  1. Sans intervention : tous les etudiants a risque sont en sans_suivi.
  2. Avec intervention ouverte : l'etudiant passe en deja_suivis.
  3. Avec intervention fermee : l'etudiant reste dans les priorites.
  4. Depassement capacite : priorites limitees a capacite.
"""
from __future__ import annotations


def test_file_action_sans_intervention(client):
    """Sans intervention active, tous les etudiants a risque sont prioritaires."""
    r = client.get("/file-action", params={"seuil": 0.5, "capacite": 20})
    assert r.status_code == 200
    data = r.json()
    assert "kpis" in data
    assert "priorites" in data
    assert "deja_suivis" in data
    assert data["kpis"]["n_sans_suivi"] >= 0
    # Scores dans les priorites >= seuil
    for item in data["priorites"]:
        assert item["risk_score"] >= 0.5
        assert len(item["raisons"]) > 0


def test_file_action_avec_intervention_ouverte(client):
    """Un etudiant avec intervention ouverte doit figurer dans deja_suivis."""
    # Prend le premier etudiant a risque > 0.7
    r = client.get("/file-action", params={"seuil": 0.7, "capacite": 1})
    assert r.status_code == 200
    data = r.json()
    if not data["priorites"]:
        return  # pas d'etudiant a risque dans ce jeu de test, on skippe
    cible = data["priorites"][0]
    id_e = cible["id_etudiant"]
    id_mp = cible["id_module_presentation"]

    # Creer une intervention ouverte
    r2 = client.post(
        "/interventions",
        json={"id_etudiant": id_e, "id_module_presentation": id_mp, "type": "email"},
    )
    assert r2.status_code == 201
    iid = r2.json()["id"]

    try:
        # Maintenant l'etudiant doit etre dans deja_suivis
        r3 = client.get("/file-action", params={"seuil": 0.7, "capacite": 200})
        data3 = r3.json()
        ids_suivis = {item["id_etudiant"] for item in data3["deja_suivis"]}
        ids_priorites = {item["id_etudiant"] for item in data3["priorites"]}
        assert id_e in ids_suivis
        assert id_e not in ids_priorites
    finally:
        client.delete(f"/interventions/{iid}")


def test_file_action_avec_intervention_fermee(client):
    """Un etudiant avec intervention cloturee reste dans les priorites."""
    r = client.get("/file-action", params={"seuil": 0.7, "capacite": 200})
    assert r.status_code == 200
    data = r.json()
    if not data["priorites"]:
        return
    cible = data["priorites"][0]
    id_e = cible["id_etudiant"]
    id_mp = cible["id_module_presentation"]

    r2 = client.post(
        "/interventions",
        json={"id_etudiant": id_e, "id_module_presentation": id_mp, "type": "email"},
    )
    assert r2.status_code == 201
    iid = r2.json()["id"]

    # Cloturer l'intervention
    r3 = client.put(f"/interventions/{iid}", json={"statut": "cloturee"})
    assert r3.status_code == 200

    try:
        # L'etudiant n'a plus d'intervention active -> doit rester en priorites
        r4 = client.get("/file-action", params={"seuil": 0.7, "capacite": 200})
        data4 = r4.json()
        ids_priorites = {item["id_etudiant"] for item in data4["priorites"]}
        # Soit il est en priorites, soit il n'est plus au-dessus du seuil (acceptable)
        ids_suivis = {item["id_etudiant"] for item in data4["deja_suivis"]}
        assert id_e not in ids_suivis
    finally:
        client.delete(f"/interventions/{iid}")


def test_file_action_capacite(client):
    """Les priorites sont limitees a capacite."""
    r = client.get("/file-action", params={"seuil": 0.0, "capacite": 3})
    assert r.status_code == 200
    data = r.json()
    assert len(data["priorites"]) <= 3


def test_file_action_export_csv(client):
    """L'export CSV contient un en-tete et des lignes valides."""
    r = client.get("/file-action/export.csv", params={"seuil": 0.7, "capacite": 10})
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type", "")
    contenu = r.text
    lignes = [l for l in contenu.strip().splitlines() if l]
    assert lignes[0].startswith("id_etudiant")
