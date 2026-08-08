"""Orchestrates transcription: calls the configured SttAdapter and
applies the service's policy for silent/no-speech audio.

No FastAPI types here (no UploadFile, no HTTPException) - this module
only knows about bytes, filenames, and the SttAdapter interface. The
api/ layer is responsible for turning TranscriptionOutcome into an
HTTP response.
"""
from __future__ import annotations

from dataclasses import dataclass

from adapters.stt.base import SttAdapter


@dataclass(frozen=True)
class TranscriptionOutcome:
    transcript: str
    detected_language: str
    duration_seconds: float
    provider: str
    has_speech: bool


class TranscriptionService:
    """Policy: audio with no detected speech returns an empty transcript
    and has_speech=False rather than an error. Silence is a valid,
    expected input (per the brief), not a failure condition - the
    caller decides what an empty transcript means for their use case.
    """

    def __init__(self, adapter: SttAdapter) -> None:
        self._adapter = adapter

    def transcribe(self, audio_bytes: bytes, filename: str, language: str) -> TranscriptionOutcome:
        result = self._adapter.transcribe(audio_bytes, filename, language)
        return TranscriptionOutcome(
            transcript=result.text,
            detected_language=result.detected_language,
            duration_seconds=result.duration_seconds,
            provider=result.provider,
            has_speech=result.is_speech,
        )