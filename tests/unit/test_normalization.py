"""Unit tests for the value/unit/date/flag normalizer.

Each test targets one edge case named in the brief. No test asserts
HTTP status codes here - that's what the integration tests are for.
"""
from __future__ import annotations

from services.normalization import (
    normalize_date,
    normalize_flag,
    normalize_unit,
    normalize_value,
)


class TestNormalizeValue:
    def test_plain_number(self) -> None:
        result = normalize_value("12.5")
        assert result.value == 12.5
        assert result.qualifier is None

    def test_censored_less_than(self) -> None:
        result = normalize_value("<0.5")
        assert result.value == 0.5
        assert result.qualifier == "<"

    def test_censored_greater_than(self) -> None:
        result = normalize_value(">100")
        assert result.value == 100.0
        assert result.qualifier == ">"

    def test_thousands_separator(self) -> None:
        result = normalize_value("12,500")
        assert result.value == 12500.0

    def test_scientific_notation_style(self) -> None:
        result = normalize_value("1.2 x 10^3")
        assert result.value == 1200.0

    def test_bare_range_is_left_unparsed(self) -> None:
        # 0.8 - 1.2 in the *value* position is ambiguous - we refuse to
        # guess a midpoint. See normalization.py module docstring.
        result = normalize_value("0.8 - 1.2")
        assert result.value is None
        assert result.raw == "0.8 - 1.2"

    def test_garbage_is_preserved_verbatim_not_guessed(self) -> None:
        result = normalize_value("see attached slip")
        assert result.value is None
        assert result.raw == "see attached slip"

    def test_empty_string(self) -> None:
        result = normalize_value("")
        assert result.value is None


class TestNormalizeUnit:
    def test_known_variant_gm_dl(self) -> None:
        assert normalize_unit("gm/dl") == "g/dL"

    def test_known_variant_case_insensitive(self) -> None:
        assert normalize_unit("MG/DL") == "mg/dL"

    def test_micro_sign_variants_both_map_to_canonical(self) -> None:
        assert normalize_unit("10^3/uL") == "10^3/µL"
        assert normalize_unit("10^3/µL") == "10^3/µL"

    def test_unknown_unit_returned_as_is(self) -> None:
        assert normalize_unit("furlongs/fortnight") == "furlongs/fortnight"


class TestNormalizeDate:
    def test_day_month_year_slash_format(self) -> None:
        assert normalize_date("12/06/2026") == "2026-06-12"

    def test_unparseable_date_returns_none(self) -> None:
        assert normalize_date("not a date") is None


class TestNormalizeFlag:
    def test_high_variants(self) -> None:
        assert normalize_flag("H") == "H"
        assert normalize_flag("high") == "H"

    def test_low_variants(self) -> None:
        assert normalize_flag("l") == "L"

    def test_unrecognised_flag_is_none_not_guessed(self) -> None:
        assert normalize_flag("??") is None

    def test_none_input(self) -> None:
        assert normalize_flag(None) is None