"""Turns raw OCR lines into a structured lab report.

Two responsibilities, kept in one file because they share the same
input (OcrResult.lines) and the same "don't guess" philosophy, but
implemented as two clearly separate functions:

  - _parse_meta: pulls header key/value pairs (patient name, age, ...)
  - _parse_results: pulls table rows into normalized test results

is_lab_report() gates both: if the OCR output doesn't look like a lab
report at all (no header keys AND no result-shaped rows), the service
returns an empty structure rather than forcing garbage into the shape.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from adapters.ocr.base import OcrAdapter
from services.normalization import normalize_date, normalize_flag, normalize_unit, normalize_value


@dataclass(frozen=True)
class LabReportMeta:
    patient_name: str | None = None
    age: str | None = None
    sex: str | None = None
    report_date: str | None = None
    lab_name: str | None = None
    reference_no: str | None = None


@dataclass(frozen=True)
class LabResult:
    test_name: str
    value: float | None
    value_qualifier: str | None
    unit: str | None
    reference_range: str | None
    flag: str | None
    raw_line: str


@dataclass(frozen=True)
class ExtractionOutcome:
    is_lab_report: bool
    provider: str
    meta: LabReportMeta = field(default_factory=LabReportMeta)
    results: list[LabResult] = field(default_factory=list)


# --- Header parsing -------------------------------------------------

_HEADER_PATTERNS: dict[str, re.Pattern[str]] = {
    "patient_name": re.compile(r"patient\s*name\s*[:\-]\s*(.+)", re.IGNORECASE),
    "age": re.compile(r"age\s*[:\-]\s*(\d+)", re.IGNORECASE),
    "sex": re.compile(r"sex\s*[:\-]\s*(male|female|other)", re.IGNORECASE),
    "report_date": re.compile(r"report\s*date\s*[:\-]\s*(.+)", re.IGNORECASE),
    "reference_no": re.compile(r"reference\s*no\.?\s*[:\-]\s*(\S+)", re.IGNORECASE),
}

# Lab name has no fixed label on many reports - it's usually the first
# all-caps-ish line before any "key: value" line appears.
_LIKELY_LAB_NAME_RE = re.compile(r"^[A-Z][A-Z\s&.,'-]{4,}$")


def _parse_meta(lines: list[str]) -> LabReportMeta:
    values: dict[str, str] = {}
    lab_name: str | None = None

    for line in lines:
        if lab_name is None and _LIKELY_LAB_NAME_RE.match(line.strip()):
            lab_name = line.strip()
            continue
        for field_name, pattern in _HEADER_PATTERNS.items():
            match = pattern.search(line)
            if match and field_name not in values:
                values[field_name] = match.group(1).strip()

    report_date = values.get("report_date")
    return LabReportMeta(
        patient_name=values.get("patient_name"),
        age=values.get("age"),
        sex=values.get("sex", "").title() or None,
        report_date=normalize_date(report_date) if report_date else None,
        lab_name=lab_name,
        reference_no=values.get("reference_no"),
    )


# --- Table row parsing ------------------------------------------------

# A result row: name, then a numeric-ish value (optionally <, >, comma,
# decimal, or "x 10^n"), then a unit token, then a reference range
# (num - num), then an optional trailing H/L flag.
_RESULT_ROW_RE = re.compile(
    r"""^(?P<name>[A-Za-z][A-Za-z0-9()./%\s]*?)\s{2,}
        (?P<value>[<>]?\s*[\d,.]+(?:\s*[x×]\s*10\s*\^?\s*-?\d+)?)\s+
        (?P<unit>\S+)\s+
        (?P<range>-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?)
        (?:\s+(?P<flag>[HL]))?\s*$
    """,
    re.VERBOSE,
)


def _parse_results(lines: list[str]) -> list[LabResult]:
    results: list[LabResult] = []
    for line in lines:
        match = _RESULT_ROW_RE.match(line.strip())
        if not match:
            continue
        normalized = normalize_value(match.group("value"))
        results.append(
            LabResult(
                test_name=match.group("name").strip(),
                value=normalized.value,
                value_qualifier=normalized.qualifier,
                unit=normalize_unit(match.group("unit")),
                reference_range=match.group("range").strip(),
                flag=normalize_flag(match.group("flag")),
                raw_line=line,
            )
        )
    return results


def _looks_like_lab_report(meta: LabReportMeta, results: list[LabResult]) -> bool:
    has_any_meta = any(
        v is not None for v in (meta.patient_name, meta.age, meta.report_date, meta.reference_no)
    )
    return has_any_meta or len(results) > 0


class ExtractionService:
    def __init__(self, adapter: OcrAdapter) -> None:
        self._adapter = adapter

    def extract(self, image_bytes: bytes, filename: str) -> ExtractionOutcome:
        ocr_result = self._adapter.extract_text(image_bytes, filename)
        raw_lines = [line.text for line in ocr_result.lines]

        meta = _parse_meta(raw_lines)
        results = _parse_results(raw_lines)

        if not _looks_like_lab_report(meta, results):
            return ExtractionOutcome(is_lab_report=False, provider=ocr_result.provider)

        return ExtractionOutcome(
            is_lab_report=True,
            provider=ocr_result.provider,
            meta=meta,
            results=results,
        )