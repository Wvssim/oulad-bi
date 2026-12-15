"""
Verification du deploiement OULAD BI.
Teste les endpoints /health, /kpis, /predict sur une instance locale ou distante.
Usage : python scripts/verifier_deploiement.py [--url http://localhost:8000]
"""
import argparse
import json
import sys
import urllib.error
import urllib.request

PASS = "[PASS]"
FAIL = "[FAIL]"


def get(url: str, timeout: int = 10) -> tuple:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
            try:
                return r.status, json.loads(body)
            except Exception:
                return r.status, {}
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


def post(url: str, data: dict, timeout: int = 10) -> tuple:
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


def verifier(base_url: str) -> bool:
    from pathlib import Path

    resultats = []

    # --- /health ---
    code, body = get(f"{base_url}/health")
    ok = code == 200 and body.get("status") == "ok"
    resultats.append((ok, f"/health => {code} {body}"))

    # --- /kpis ---
    code, body = get(f"{base_url}/kpis")
    ok = code == 200 and "nb_etudiants" in body and body.get("nb_etudiants", 0) > 0
    resultats.append((ok, f"/kpis => {code} nb_etudiants={body.get('nb_etudiants')}"))

    # --- /predict ---
    payload = {"id_etudiant": 11391, "id_module_presentation": 1}
    code, body = post(f"{base_url}/predict", payload)
    ok = (
        code == 200
        and "risk_score" in body
        and "raisons" in body
        and isinstance(body.get("raisons"), list)
        and len(body["raisons"]) > 0
    )
    resultats.append(
        (ok, f"/predict => {code} risk_score={body.get('risk_score')} "
             f"nb_raisons={len(body.get('raisons', []))}")
    )

    # --- frontend statique (optionnel — absent en dev pur) ---
    code, _ = get(f"{base_url}/")
    ok = code in (200, 404)  # 404 acceptable si frontend non buildé
    resultats.append((ok, f"GET / (frontend statique) => {code}"))

    # --- /cohorte/scorer (endpoint v9) ---
    # GET => 200 (SPA catch-all sert index.html pour toutes les routes frontend)
    # La route POST /cohorte/scorer est testée séparément.
    code, _ = get(f"{base_url}/cohorte/scorer")
    ok = code == 200
    resultats.append((ok, f"/cohorte/scorer [GET => SPA] => {code} (200 attendu)"))

    # --- model.joblib present ---
    joblib_path = Path(__file__).parent.parent / "backend" / "ml" / "model.joblib"
    ok = joblib_path.exists()
    resultats.append((ok, f"model.joblib present : {ok} ({joblib_path})"))

    # --- snapshots CSV presents ---
    data_dir = Path(__file__).parent.parent / "backend" / "data"
    csvs = list(data_dir.glob("*.csv"))
    ok = len(csvs) >= 5
    resultats.append((ok, f"CSV snapshots : {len(csvs)} fichier(s) dans backend/data/"))

    # --- Affichage ---
    print(f"\n=== Verification deploiement OULAD BI --- {base_url} ===\n")
    echecs = 0
    for succes, message in resultats:
        statut = PASS if succes else FAIL
        print(f"  {statut} {message}")
        if not succes:
            echecs += 1

    print(f"\n  Resultat : {len(resultats) - echecs}/{len(resultats)} PASS", end="")
    if echecs:
        print(f" --- {echecs} FAIL(S)")
    else:
        print(" --- tout est bon")
    print()

    return echecs == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verification deploiement OULAD BI")
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="URL de base de l'API (defaut: http://localhost:8000)",
    )
    args = parser.parse_args()

    ok = verifier(args.url)
    sys.exit(0 if ok else 1)
