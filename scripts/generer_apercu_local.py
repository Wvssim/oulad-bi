"""Genere un apercu local 100% statique (un seul fichier HTML, sans serveur,
sans dependance reseau) a partir des agregats deja calcules dans
docs/profiling/dashboard_data.json.

Usage : python scripts/generer_apercu_local.py
Resultat : apercu/index.html (a ouvrir directement dans un navigateur).
"""

from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "docs" / "profiling" / "dashboard_data.json"
GABARIT = RACINE / "scripts" / "dashboard" / "apercu_local_template.html"
SORTIE = RACINE / "apercu" / "index.html"

PLACEHOLDER = "/*__OULAD_DATA_JSON__*/"


def main() -> None:
    donnees = json.loads(DONNEES.read_text(encoding="utf-8"))
    gabarit = GABARIT.read_text(encoding="utf-8")

    if PLACEHOLDER not in gabarit:
        raise SystemExit(f"Placeholder {PLACEHOLDER} introuvable dans le gabarit.")

    page = gabarit.replace(PLACEHOLDER, json.dumps(donnees, ensure_ascii=False))

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8")
    print(f"Apercu local écrit dans {SORTIE.relative_to(RACINE)} ({SORTIE.stat().st_size / 1024:.1f} Ko)")


if __name__ == "__main__":
    main()
