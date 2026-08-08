"""Request/response schemas for POST /api/v1/documents/extract."""
from __future__ import annotations

from pydantic import BaseModel


class LabReportMetaResponse(BaseModel):
    patient_name: str | None
    age: str | None
    sex: str | None
    report_date: str | None
    lab_name: str | None
    reference_no: str | None


class LabResultResponse(BaseModel):
    test_name: str
    value: float | None
    value_qualifier: str | None
    unit: str | None
    reference_range: str | None
    flag: str | None
    raw_line: str


class ExtractResponse(BaseModel):
    is_lab_report: bool
    provider: str
    meta: LabReportMetaResponse
    results: list[LabResultResponse]