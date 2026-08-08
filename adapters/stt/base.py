"""Contract every speech-to-text provider must satisfy.

services/ talks to this interface only. It never imports whisper,
an HTTP client for a cloud STT API, or anything provider-specific -
that all stays behind SttAdapter implementations in this package.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    detected_language: str  # "bn" or "en" - never "auto", that's a request-time hint only
    duration_seconds: float
    provider: str
    is_speech: bool  # False for silence/pure-noise inputs, see docstring below


class SttAdapter(ABC):
    """A provider that turns audio bytes into a transcript.

    language_hint is what the caller asked for: "bn", "en", or "auto".
    The adapter decides what to do with "auto" (detect) - it always
    returns a concrete detected_language, never "auto".

    For audio that contains no discernible speech (silence, pure
    ambient noise), implementations return a result with is_speech=False
    and an empty text field, rather than raising or fabricating words.
    """

    @abstractmethod
    def transcribe(self, audio_bytes: bytes, filename: str, language_hint: str) -> TranscriptionResult:
        raise NotImplementedError