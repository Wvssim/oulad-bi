from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

os.environ["SQLITE_PATH"] = str(BACKEND_DIR / "tests" / "test_interventions.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.data_loader import charger_donnees  # noqa: E402

# Snapshots CSV absents en CI (backend/data/*.csv non versionnés)
_DATA_DIR = BACKEND_DIR / "data"
_DATA_DISPONIBLE = _DATA_DIR.exists() and any(_DATA_DIR.glob("*.csv"))


@pytest.fixture(scope="session", autouse=True)
def _preparer_base():
    if not _DATA_DISPONIBLE:
        pytest.skip("snapshots CSV absents — tests ignorés en CI (données non versionnées)")
    init_db()
    charger_donnees()
    yield
    engine.dispose()
    db_path = Path(os.environ["SQLITE_PATH"])
    if db_path.exists():
        db_path.unlink()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
