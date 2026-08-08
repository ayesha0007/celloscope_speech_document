"""Typed settings for the service.

Everything that varies between environments (which provider adapter to
use, size limits, model paths) lives here and nowhere else. Adapters and
services receive a Settings instance rather than reading os.environ
directly, so tests can construct their own Settings without touching
the process environment.
"""
from __future__ import annotations

from enum import Enum

from pydantic_settings import BaseSettings, SettingsConfigDict


class SttProvider(str, Enum):
    MOCK = "mock"
    WHISPER_LOCAL = "whisper_local"


class OcrProvider(str, Enum):
    MOCK = "mock"
    TESSERACT_LOCAL = "tesseract_local"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Provider selection ---
    stt_provider: SttProvider = SttProvider.MOCK
    ocr_provider: OcrProvider = OcrProvider.MOCK

    # --- Upload limits (endpoint 1 & 2 share the same ceiling per the brief) ---
    max_upload_size_mb: int = 25

    # --- Mock adapter fixtures ---
    mock_stt_fixtures_dir: str = "tests/fixtures/audio"
    mock_ocr_fixtures_dir: str = "tests/fixtures/documents"

    # --- Whisper (real STT) ---
    whisper_model_size: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    # --- Tesseract (real OCR) ---
    tesseract_lang: str = "eng"


def get_settings() -> Settings:
    """Factory so FastAPI's Depends() can cache/override this in tests."""
    return Settings()