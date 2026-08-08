"""Mock OCR adapter.

Same pattern as MockSttAdapter: replay a pre-recorded JSON fixture keyed
by filename stem, falling back to default.json for unmatched files. No
image is ever actually decoded - this adapter doesn't know what a
lab report looks like, it just returns canned lines.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.ocr.base import OcrAdapter, OcrLine, OcrResult

_DEFAULT_FIXTURE_NAME = "default"


class MockOcrAdapter(OcrAdapter):
    def __init__(self, fixtures_dir: str) -> None:
        self._fixtures_dir = Path(fixtures_dir)

    def extract_text(self, image_bytes: bytes, filename: str) -> OcrResult:
        stem = Path(filename).stem
        fixture = self._load_fixture(stem) or self._load_fixture(_DEFAULT_FIXTURE_NAME)
        if fixture is None:
            raise FileNotFoundError(
                f"No mock fixture for '{filename}' and no '{_DEFAULT_FIXTURE_NAME}.json' "
                f"fallback in {self._fixtures_dir}"
            )
        lines = [
            OcrLine(text=item["text"], confidence=item.get("confidence"))
            for item in fixture["lines"]
        ]
        return OcrResult(lines=lines, provider="mock")

    def _load_fixture(self, stem: str) -> dict[str, Any] | None:
        path = self._fixtures_dir / f"{stem}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))