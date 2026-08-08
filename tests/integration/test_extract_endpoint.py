"""Integration test for POST /api/v1/documents/extract against the mock adapter."""
from __future__ import annotations

from fastapi.testclient import TestClient


class TestExtractEndpoint:
    def test_clean_lab_report_is_parsed_with_all_rows(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/documents/extract",
            files={"file": ("sample_clean.jpg", b"irrelevant bytes", "image/jpeg")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["is_lab_report"] is True
        assert body["meta"]["patient_name"] == "Rahim Uddin"
        assert len(body["results"]) == 4
        # every result must carry raw_line verbatim (brief requirement #5)
        assert all(r["raw_line"] for r in body["results"])

    def test_non_lab_report_degrades_gracefully(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/documents/extract",
            files={"file": ("sample_not_a_lab_report.jpg", b"irrelevant bytes", "image/jpeg")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["is_lab_report"] is False
        assert body["results"] == []

    def test_unsupported_format_returns_structured_400(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/documents/extract",
            files={"file": ("report.pdf", b"x", "application/pdf")},
        )
        assert response.status_code == 400
        assert response.json()["error"] == "unsupported_format"