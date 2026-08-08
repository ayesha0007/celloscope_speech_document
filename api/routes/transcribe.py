"""POST /api/v1/transcribe"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, UploadFile

from api.dependencies import get_transcription_service
from api.schemas.transcribe import TranscribeResponse
from api.validation import validate_audio_upload, validate_language
from core.config import Settings, get_settings
from services.transcription_service import TranscriptionService

router = APIRouter(prefix="/api/v1", tags=["transcribe"])


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    file: UploadFile,
    language: str = Form("auto"),
    settings: Settings = Depends(get_settings),
    service: TranscriptionService = Depends(get_transcription_service),
) -> TranscribeResponse:
    validate_language(language)
    audio_bytes = await file.read()
    validate_audio_upload(
        file.filename or "", size_bytes=len(audio_bytes), max_size_mb=settings.max_upload_size_mb
    )

    outcome = service.transcribe(audio_bytes, file.filename or "upload", language)
    return TranscribeResponse(
        transcript=outcome.transcript,
        detected_language=outcome.detected_language,
        duration_seconds=outcome.duration_seconds,
        provider=outcome.provider,
        has_speech=outcome.has_speech,
    )