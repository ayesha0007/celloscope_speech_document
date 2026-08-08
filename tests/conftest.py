"""Shared fixtures for integration tests.

Forces mock providers regardless of the developer's local .env, so
these tests never accidentally try to load whisper/tesseract.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("STT_PROVIDER", "mock")
    monkeypatch.setenv("OCR_PROVIDER", "mock")

    from api.dependencies import _cached_settings
    _cached_settings.cache_clear()  # env vars above only take effect on a fresh Settings()

    from api.main import app
    return TestClient(app)