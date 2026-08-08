"""Real STT adapter backed by faster-whisper (local, no API key).

Imported only when STT_PROVIDER=whisper_local is selected - see
api/dependencies.py. First use downloads the model weights from
Hugging Face and caches them locally; subsequent runs are offline.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from faster_whisper import WhisperModel

from adapters.stt.base import SttAdapter, TranscriptionResult

# Below these thresholds, faster-whisper is essentially guessing at
# noise - we treat the result as "no speech detected" rather than
# returning a low-confidence transcript as if it were a real one.
_NO_SPEECH_AVG_LOGPROB_THRESHOLD = -1.0
_NO_SPEECH_PROB_THRESHOLD = 0.6


class WhisperLocalAdapter(SttAdapter):
    def __init__(self, model_size: str, device: str, compute_type: str) -> None:
        # Loading the model is the expensive part. api/dependencies.py
        # currently constructs a fresh adapter per request, which means
        # a fresh model load per request too - an accepted tradeoff for
        # this exercise's scope, documented in DECISIONS.md.
        self._model = WhisperModel(model_size, device=device, compute_type=compute_type)

    def transcribe(self, audio_bytes: bytes, filename: str, language_hint: str) -> TranscriptionResult:
        language = None if language_hint == "auto" else language_hint

        with tempfile.NamedTemporaryFile(suffix=Path(filename).suffix or ".wav") as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            segments, info = self._model.transcribe(tmp.name, language=language, vad_filter=True)
            segments = list(segments)

        if not segments:
            return TranscriptionResult(
                text="",
                detected_language=info.language or language_hint,
                duration_seconds=info.duration,
                provider="whisper_local",
                is_speech=False,
            )

        avg_logprob = sum(s.avg_logprob for s in segments) / len(segments)
        avg_no_speech_prob = sum(s.no_speech_prob for s in segments) / len(segments)
        is_speech = not (
            avg_logprob < _NO_SPEECH_AVG_LOGPROB_THRESHOLD
            or avg_no_speech_prob > _NO_SPEECH_PROB_THRESHOLD
        )

        text = "".join(s.text for s in segments).strip() if is_speech else ""

        return TranscriptionResult(
            text=text,
            detected_language=info.language or language_hint,
            duration_seconds=info.duration,
            provider="whisper_local",
            is_speech=is_speech,
        )