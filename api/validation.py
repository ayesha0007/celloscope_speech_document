"""Upload validation: format and size checks.

Pure functions operating on filename/size, not on FastAPI's UploadFile
directly - testable without spinning up the app or a real file.
"""
from __future__ import annotations

from api.errors import ValidationError

_ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
_ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
_ALLOWED_LANGUAGES = {"bn", "en", "auto"}


def _extension_of(filename: str) -> str:
    idx = filename.rfind(".")
    return filename[idx:].lower() if idx != -1 else ""


def validate_audio_upload(filename: str, size_bytes: int, max_size_mb: int) -> None:
    ext = _extension_of(filename)
    if ext not in _ALLOWED_AUDIO_EXTENSIONS:
        raise ValidationError(
            error="unsupported_format",
            detail=f"'{ext or filename}' is not a supported audio format. "
                   f"Supported: {sorted(_ALLOWED_AUDIO_EXTENSIONS)}",
        )
    _validate_size(size_bytes, max_size_mb)


def validate_image_upload(filename: str, size_bytes: int, max_size_mb: int) -> None:
    ext = _extension_of(filename)
    if ext not in _ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            error="unsupported_format",
            detail=f"'{ext or filename}' is not a supported image format. "
                   f"Supported: {sorted(_ALLOWED_IMAGE_EXTENSIONS)}",
        )
    _validate_size(size_bytes, max_size_mb)


def _validate_size(size_bytes: int, max_size_mb: int) -> None:
    max_bytes = max_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise ValidationError(
            error="file_too_large",
            detail=f"File is {size_bytes} bytes, exceeds the {max_size_mb}MB limit.",
        )


def validate_language(language: str) -> None:
    if language not in _ALLOWED_LANGUAGES:
        raise ValidationError(
            error="invalid_language",
            detail=f"'{language}' is not supported. Use one of {sorted(_ALLOWED_LANGUAGES)}.",
        )