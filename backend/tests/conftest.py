"""Pytest fixtures providing isolated SQLite storage and FastAPI TestClient."""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
from backend.storage.sqlite_store import SQLiteStorage


@pytest.fixture()
def test_db_path(tmp_path: Path) -> str:
    return str(tmp_path / "test_traceiq.db")


@pytest.fixture()
def test_settings(test_db_path: str) -> Settings:
    return Settings(
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        db_path=test_db_path,
        prometheus_url="",
        jaeger_url="",
        otel_endpoint="",
    )


@pytest.fixture()
def client(test_settings: Settings) -> TestClient:
    storage = SQLiteStorage(test_settings.db_path)
    app = create_app(cfg=test_settings, storage=storage, auto_seed=True)
    with TestClient(app) as test_client:
        yield test_client
