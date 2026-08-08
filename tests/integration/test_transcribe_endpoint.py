"""Integration test for POST /api/v1/transcribe against the mock adapter."""
from __future__ import annotations

from fastapi.testclient import TestClient


class TestTranscribeEndpoint:
    def test_known_fixture_returns_expected_transcript(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/transcribe",
            files={"file": ("sample_en.wav", b"irrelevant bytes", "audio/wav")},
            data={"language": "auto"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["has_speech"] is True
        assert body["detected_language"] == "en"
        assert body["provider"] == "mock"

    def test_silence_fixture_returns_empty_transcript(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/transcribe",
            files={"file": ("silence.wav", b"irrelevant bytes", "audio/wav")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["has_speech"] is False
        assert body["transcript"] == ""

    def test_unsupported_format_returns_structured_400(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/transcribe",
            files={"file": ("malware.exe", b"x", "application/octet-stream")},
        )
        assert response.status_code == 400
        assert response.json()["error"] == "unsupported_format"

    def test_oversized_file_returns_structured_400(self, client: TestClient) -> None:
        too_big = b"0" * (26 * 1024 * 1024)
        response = client.post(
            "/api/v1/transcribe",
            files={"file": ("sample_en.wav", too_big, "audio/wav")},
        )
        assert response.status_code == 400
        assert response.json()["error"] == "file_too_large"

    def test_invalid_language_returns_structured_400(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/transcribe",
            files={"file": ("sample_en.wav", b"x", "audio/wav")},
            data={"language": "fr"},
        )
        assert response.status_code == 400
        assert response.json()["error"] == "invalid_language"