"""Unit tests for upload validation - the other half of brief
requirement #12 ('meaningful tests on ... the validation path')."""
from __future__ import annotations

import pytest

from api.errors import ValidationError
from api.validation import validate_audio_upload, validate_image_upload, validate_language


class TestAudioValidation:
    def test_accepts_known_format(self) -> None:
        validate_audio_upload("sample.wav", size_bytes=1000, max_size_mb=25)  # no raise

    def test_rejects_unsupported_extension(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            validate_audio_upload("sample.exe", size_bytes=1000, max_size_mb=25)
        assert exc_info.value.error == "unsupported_format"

    def test_rejects_file_over_size_limit(self) -> None:
        too_big = 26 * 1024 * 1024
        with pytest.raises(ValidationError) as exc_info:
            validate_audio_upload("sample.wav", size_bytes=too_big, max_size_mb=25)
        assert exc_info.value.error == "file_too_large"

    def test_accepts_file_exactly_at_limit(self) -> None:
        exactly_25mb = 25 * 1024 * 1024
        validate_audio_upload("sample.wav", size_bytes=exactly_25mb, max_size_mb=25)


class TestImageValidation:
    def test_accepts_known_format(self) -> None:
        validate_image_upload("scan.jpg", size_bytes=1000, max_size_mb=25)

    def test_rejects_unsupported_extension(self) -> None:
        with pytest.raises(ValidationError):
            validate_image_upload("scan.pdf", size_bytes=1000, max_size_mb=25)


class TestLanguageValidation:
    def test_accepts_bn_en_auto(self) -> None:
        for lang in ("bn", "en", "auto"):
            validate_language(lang)

    def test_rejects_unknown_language(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            validate_language("fr")
        assert exc_info.value.error == "invalid_language"