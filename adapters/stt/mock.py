"""Mock STT adapter.

Replays a pre-recorded JSON response for a given input file instead of
calling any real model or API. Fixture selection is by filename stem:
upload "sample_en.wav" and tests/fixtures/audio/sample_en.json is used.
If no fixture matches the filename, a generic default.json fixture is
used instead - unknown files never crash the request, they just get an
obviously-placeholder response.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.stt.base import SttAdapter, TranscriptionResult

_DEFAULT_FIXTURE_NAME = "default"


class MockSttAdapter(SttAdapter):
    def __init__(self, fixtures_dir: str) -> None:
        self._fixtures_dir = Path(fixtures_dir)

    def transcribe(self, audio_bytes: bytes, filename: str, language_hint: str) -> TranscriptionResult:
        stem = Path(filename).stem
        fixture = self._load_fixture(stem) or self._load_fixture(_DEFAULT_FIXTURE_NAME)
        if fixture is None:
            raise FileNotFoundError(
                f"No mock fixture for '{filename}' and no '{_DEFAULT_FIXTURE_NAME}.json' "
                f"fallback in {self._fixtures_dir}"
            )
        return TranscriptionResult(
            text=fixture["text"],
            detected_language=fixture["detected_language"],
            duration_seconds=fixture["duration_seconds"],
            provider="mock",
            is_speech=fixture.get("is_speech", True),
        )

    def _load_fixture(self, stem: str) -> dict[str, Any] | None:
        path = self._fixtures_dir / f"{stem}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))