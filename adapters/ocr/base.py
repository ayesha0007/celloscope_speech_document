"""Contract every OCR provider must satisfy.

Deliberately dumb: an OcrAdapter's only job is pixels-in, text-lines-out.
It knows nothing about "patient_name" or "reference_range" - turning
raw OCR lines into a structured lab report is services/extraction_service.py's
job. That split is what lets us swap Tesseract for a cloud OCR API later
without touching a single line of parsing logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float | None  # 0-100, None if the provider doesn't expose one


@dataclass(frozen=True)
class OcrResult:
    lines: list[OcrLine]
    provider: str


class OcrAdapter(ABC):
    @abstractmethod
    def extract_text(self, image_bytes: bytes, filename: str) -> OcrResult:
        raise NotImplementedError