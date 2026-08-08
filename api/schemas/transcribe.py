"""Request/response schemas for POST /api/v1/transcribe."""
from __future__ import annotations

from pydantic import BaseModel, Field


class TranscribeResponse(BaseModel):
    transcript: str
    detected_language: str = Field(..., description="'bn' or 'en' - the actual detected language, never 'auto'")
    duration_seconds: float
    provider: str
    has_speech: bool = Field(..., description="False for silence/pure-noise input")