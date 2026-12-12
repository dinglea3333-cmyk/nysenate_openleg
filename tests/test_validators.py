"""Tests for validators.py."""

import pytest

from nysenate_openleg.validators import check_chamber, check_session, parse_print_no


def test_check_session_accepts_odd_years():
    assert check_session(2025) == 2025
    assert check_session(2009) == 2009


def test_check_session_even_year_suggests_previous_year():
    with pytest.raises(ValueError, match="2023"):
        check_session(2024)


def test_check_session_rejects_years_before_2009():
    with pytest.raises(ValueError, match="2009"):
        check_session(1990)


def test_check_session_rejects_strings():
    with pytest.raises(TypeError):
        check_session("2025")


@pytest.mark.parametrize("given, expected", [
    ("senate", "senate"),
    ("SENATE", "senate"),
    ("Assembly", "assembly"),
])
def test_check_chamber_lowercases(given, expected):
    assert check_chamber(given) == expected


def test_check_chamber_rejects_typo():
    with pytest.raises(ValueError):
        check_chamber("Senat")


@pytest.mark.parametrize("given, expected", [
    ("S1234A", {"prefix": "S", "number": 1234, "amendment": "A"}),
    ("A567", {"prefix": "A", "number": 567, "amendment": ""}),
    (" s1234a ", {"prefix": "S", "number": 1234, "amendment": "A"}),
])
def test_parse_print_no(given, expected):
    assert parse_print_no(given) == expected


@pytest.mark.parametrize("bad", ["X1", "S123456", "XXS1AYY", ""])
def test_parse_print_no_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        parse_print_no(bad)


def test_check_year_accepts_even_years():
    from nysenate_openleg.validators import check_year

    assert check_year(2026) == 2026


def test_check_year_rejects_old_years():
    from nysenate_openleg.validators import check_year

    with pytest.raises(ValueError):
        check_year(2000)


def test_check_law_id():
    from nysenate_openleg.validators import check_law_id

    assert check_law_id(" edn ") == "EDN"
    with pytest.raises(ValueError):
        check_law_id("EDUCATION")
