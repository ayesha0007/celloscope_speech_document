"""Custom exceptions and their HTTP mapping.

Validation failures raise ValidationError; api/main.py registers a
handler that turns it into a structured ErrorResponse instead of a
500 / raw stack trace.
"""
from __future__ import annotations


class ValidationError(Exception):
    def __init__(self, error: str, detail: str) -> None:
        self.error = error
        self.detail = detail
        super().__init__(detail)