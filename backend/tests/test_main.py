from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import health
from app.core.config import Settings
from app.main import app

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {}}


def test_ready(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr(health, "check_database", lambda: None)
    monkeypatch.setattr(health, "get_settings", lambda: Settings(storage_dir=tmp_path / "files"))
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "storage": "ok"}}


def test_not_ready_without_database(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    def fail() -> None:
        raise RuntimeError("postgresql://user:secret@db")

    monkeypatch.setattr(health, "check_database", fail)
    monkeypatch.setattr(health, "get_settings", lambda: Settings(storage_dir=tmp_path))
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "checks": {"database": "unavailable", "storage": "ok"},
    }
    assert "secret" not in response.text
