"""Wires Settings -> concrete adapters -> services.

This is the one place where "which adapter implementation" gets
decided from configuration. Routes depend on the service factories
below, never on a concrete adapter class directly.
"""
from __future__ import annotations

from functools import lru_cache

from adapters.ocr.base import OcrAdapter
from adapters.ocr.mock import MockOcrAdapter
from adapters.stt.base import SttAdapter
from adapters.stt.mock import MockSttAdapter
from core.config import OcrProvider, Settings, SttProvider, get_settings
from services.extraction_service import ExtractionService
from services.transcription_service import TranscriptionService


@lru_cache
def _cached_settings() -> Settings:
    return get_settings()


def get_stt_adapter() -> SttAdapter:
    settings = _cached_settings()
    if settings.stt_provider == SttProvider.MOCK:
        return MockSttAdapter(settings.mock_stt_fixtures_dir)
    if settings.stt_provider == SttProvider.WHISPER_LOCAL:
        from adapters.stt.whisper_local import WhisperLocalAdapter  # lazy: heavy dep

        return WhisperLocalAdapter(
            model_size=settings.whisper_model_size,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
    raise ValueError(f"Unknown STT provider: {settings.stt_provider}")


def get_ocr_adapter() -> OcrAdapter:
    settings = _cached_settings()
    if settings.ocr_provider == OcrProvider.MOCK:
        return MockOcrAdapter(settings.mock_ocr_fixtures_dir)
    if settings.ocr_provider == OcrProvider.TESSERACT_LOCAL:
        from adapters.ocr.tesseract_local import TesseractLocalAdapter  # lazy: heavy dep

        return TesseractLocalAdapter(lang=settings.tesseract_lang)
    raise ValueError(f"Unknown OCR provider: {settings.ocr_provider}")


def get_transcription_service() -> TranscriptionService:
    return TranscriptionService(get_stt_adapter())


def get_extraction_service() -> ExtractionService:
    return ExtractionService(get_ocr_adapter())