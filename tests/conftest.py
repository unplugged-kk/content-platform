"""Pytest fixtures providing isolated temporary SQLite database and media store."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from reel_factory.api.main import create_app
from reel_factory.config import settings
from reel_factory.db import Base, create_db_engine, get_db


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_reel_factory.db"
    media_root = tmp_path / "media"
    media_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "database_url", f"sqlite:///{db_file}")
    monkeypatch.setattr(settings, "media_root", media_root)
    monkeypatch.setattr(settings, "ceh_enabled", False)
    monkeypatch.setattr(settings, "instagram_enabled", False)

    test_engine = create_db_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    app = create_app()

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
