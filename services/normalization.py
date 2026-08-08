"""Pure functions that turn messy OCR value/unit/date/flag strings into
a canonical form.

Canonical value schema
-----------------------
Every numeric result becomes a NormalizedValue:
    value:      float | None   - the numeric magnitude, None if it could
                                  not be parsed with confidence
    qualifier:  str | None     - "<", ">", or None. Present when the lab
                                  reported a censored value like "<0.5".
    raw:        str            - exactly what was passed in, untouched

We never guess a number for input we can't parse: if `value` is None,
`raw` still carries the original text so nothing is silently dropped.

Known ambiguity (documented, not resolved by guessing): the brief's
example values include "0.8 - 1.2", which reads as a *range*, not a
single value. A range is not reducible to one number without picking
a side, so a bare range appearing in the *value* position is treated
as unparsed (value=None) rather than inventing a midpoint. See
DECISIONS.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from dateutil import parser as date_parser


@dataclass(frozen=True)
class NormalizedValue:
    value: float | None
    qualifier: str | None
    raw: str

    @property
    def parsed(self) -> bool:
        return self.value is not None


_COMPARATOR_RE = re.compile(r"^\s*(?P<op>[<>]=?)\s*(?P<num>.+)$")
_THOUSANDS_RE = re.compile(r"(?<=\d),(?=\d{3}(?:\D|$))")
_SCI_RE = re.compile(
    r"^\s*(?P<mantissa>-?\d+(?:\.\d+)?)\s*[x×]\s*10\s*\^?\s*(?P<exp>-?\d+)\s*$",
    re.IGNORECASE,
)
_PLAIN_NUM_RE = re.compile(r"^\s*-?\d+(?:\.\d+)?\s*$")
_RANGE_RE = re.compile(r"^\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*$")


def normalize_value(raw: str) -> NormalizedValue:
    """Parse a lab-result value string into a numeric magnitude.

    Handles: plain numbers ("12.5"), comparator-prefixed / censored
    values ("<0.5", ">100"), thousands separators ("12,500"), and
    scientific-notation-style values ("1.2 x 10^3"). A bare range
    ("0.8 - 1.2") in the value position is left unparsed - see module
    docstring.
    """
    text = raw.strip()
    if not text:
        return NormalizedValue(value=None, qualifier=None, raw=raw)

    if _RANGE_RE.match(text):
        return NormalizedValue(value=None, qualifier=None, raw=raw)

    qualifier = None
    body = text
    m = _COMPARATOR_RE.match(text)
    if m:
        qualifier = m.group("op")
        body = m.group("num").strip()

    body_no_commas = _THOUSANDS_RE.sub("", body)

    sci = _SCI_RE.match(body_no_commas)
    if sci:
        mantissa = float(sci.group("mantissa"))
        exponent = int(sci.group("exp"))
        return NormalizedValue(value=mantissa * (10**exponent), qualifier=qualifier, raw=raw)

    if _PLAIN_NUM_RE.match(body_no_commas):
        return NormalizedValue(value=float(body_no_commas), qualifier=qualifier, raw=raw)

    return NormalizedValue(value=None, qualifier=qualifier, raw=raw)


_UNIT_CANONICAL_MAP = {
    "mg/dl": "mg/dL",
    "gm/dl": "g/dL",
    "g/dl": "g/dL",
    "mmol/l": "mmol/L",
    "10^3/ul": "10^3/µL",
    "10^3/µl": "10^3/µL",
    "10 3/ul": "10^3/µL",
}


def normalize_unit(raw: str) -> str:
    """Map known unit spelling variants to one canonical spelling per unit.

    Matching is case-insensitive and ignores surrounding whitespace.
    Units not in the known map are returned exactly as given - we do
    not guess an unfamiliar unit into a canonical bucket.
    """
    key = raw.strip().lower()
    key = key.replace("μ", "µ")  # µ and μ look identical but are different unicode chars# normalise the two visually-identical micro signs before lookup
    return _UNIT_CANONICAL_MAP.get(key, raw.strip())


def normalize_date(raw: str) -> str | None:
    """Parse a date string into ISO 8601 (YYYY-MM-DD).

    Assumes day-before-month for ambiguous all-numeric dates
    (12/06/2026 -> 12 June 2026), matching the convention used on
    Bangladeshi lab reports. Returns None if dateutil cannot parse it
    at all - callers must fall back to the raw string, never a guess.
    """
    text = raw.strip()
    if not text:
        return None
    try:
        parsed = date_parser.parse(text, dayfirst=True)
    except (ValueError, OverflowError):
        return None
    return parsed.date().isoformat()


def normalize_flag(raw: str | None) -> str | None:
    """Canonicalise a result flag to 'H', 'L', or None.

    Anything else (blank, unrecognised marker) is returned as None
    rather than guessed - flags are used clinically and a wrong guess
    is worse than an absent one.
    """
    if raw is None:
        return None
    text = raw.strip().upper()
    if text in ("H", "HIGH"):
        return "H"
    if text in ("L", "LOW"):
        return "L"
    return None