"""Tests for src/wmo_codes.py — the WMO weather code lookup table.

Pure unit tests with no I/O. Verifies the mapping is internally consistent
and that unknown codes are handled gracefully via .get() with a fallback.
"""

import pytest

from src.wmo_codes import WMO_CODES

pytestmark = pytest.mark.unit


def test_wmo_codes_is_non_empty():
    """The mapping has at least one entry."""
    assert len(WMO_CODES) > 0


def test_all_keys_are_ints():
    """All WMO codes are integers (Open-Meteo returns integer weather_code values)."""
    assert all(isinstance(k, int) for k in WMO_CODES)


def test_all_values_are_non_empty_strings():
    """All descriptions are non-empty strings."""
    assert all(isinstance(v, str) and len(v) > 0 for v in WMO_CODES.values())


def test_all_codes_are_non_negative():
    """Every key in the map is >= 0 (WMO codes are non-negative integers)."""
    assert all(k >= 0 for k in WMO_CODES)


def test_known_clear_sky_code():
    """WMO code 0 maps to 'Clear sky'."""
    assert WMO_CODES[0] == "Clear sky"


def test_known_mainly_clear_code():
    """WMO code 1 maps to 'Mainly clear' (used in mock fixtures throughout tests)."""
    assert WMO_CODES[1] == "Mainly clear"


def test_known_thunderstorm_code():
    """WMO code 95 maps to 'Thunderstorm'."""
    assert WMO_CODES[95] == "Thunderstorm"


def test_known_heavy_snow_code():
    """WMO code 75 maps to 'Heavy snowfall'."""
    assert WMO_CODES[75] == "Heavy snowfall"


def test_known_thunderstorm_with_hail_codes():
    """WMO codes 96 and 99 distinguish slight vs heavy hail thunderstorms."""
    assert WMO_CODES[96] == "Thunderstorm with slight hail"
    assert WMO_CODES[99] == "Thunderstorm with heavy hail"


def test_unknown_code_get_fallback():
    """Unknown codes return the fallback string via .get(), not a KeyError."""
    assert WMO_CODES.get(9999, "Unknown conditions") == "Unknown conditions"


def test_negative_code_not_in_map():
    """Negative codes are not present in the map."""
    assert -1 not in WMO_CODES
