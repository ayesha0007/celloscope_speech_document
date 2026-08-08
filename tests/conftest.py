"""Forces mock providers for integration tests, regardless of local .env."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("STT_PROVIDER", "mock")
    monkeypatch.setenv("OCR_PROVIDER", "mock")

    from api.dependencies import _cached_settings
    _cached_settings.cache_clear()

    from api.main import app
    return TestClient(app)
