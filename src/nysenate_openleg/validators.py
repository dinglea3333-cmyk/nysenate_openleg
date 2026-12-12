"""Input validation with regular expressions.

The API silently accepts some bad input (an even session year, a year
before 2009), so we check the input first and give a clear error.
"""

import re

# Bill print number, for example S1234 or A567B:
# one prefix letter, 1 to 5 digits, an optional amendment letter
BILL_PATTERN = re.compile(r"^([SAJKLRECB])(\d{1,5})([A-Z]?)$")

# Law ID: three letters, for example EDN (Education Law)
LAW_ID_PATTERN = re.compile(r"^[A-Z]{3}$")


def check_session(session):
    """Check that a session year is valid and return it.

    Sessions are two years long and start in odd years (2023, 2025).
    The API has data from 2009 on.

    Parameters
    ----------
    session : int
        Session year.

    Returns
    -------
    int
        The same session year.

    Raises
    ------
    TypeError
        If session is not an int.
    ValueError
        If session is before 2009 or an even year.
    """
    if not isinstance(session, int):
        raise TypeError(f"session must be an int, got {session!r}")
    if session < 2009:
        raise ValueError(f"No data before 2009, got {session}")
    if session % 2 == 0:
        raise ValueError(
            f"Sessions start in odd years. Did you mean {session - 1}?"
        )
    return session


def check_chamber(chamber):
    """Return 'senate' or 'assembly' in lower case, or raise ValueError.

    Parameters
    ----------
    chamber : str
        "senate" or "assembly", in any case.

    Returns
    -------
    str
        The chamber in lower case.
    """
    chamber = chamber.lower()
    if chamber not in ("senate", "assembly"):
        raise ValueError(f"chamber must be 'senate' or 'assembly', got {chamber!r}")
    return chamber


def parse_print_no(print_no):
    """Split a bill print number such as 'S1234A' into its parts.

    Parameters
    ----------
    print_no : str
        Bill print number, in any case, for example "S1234A" or "a567".

    Returns
    -------
    dict
        Keys "prefix" (str), "number" (int) and "amendment" (str, may be "").

    Raises
    ------
    ValueError
        If print_no is not a valid bill print number.
    """
    m = BILL_PATTERN.match(print_no.strip().upper())
    if m is None:
        raise ValueError(f"Not a valid bill print number: {print_no!r}")
    prefix, number, amendment = m.groups()
    return {"prefix": prefix, "number": int(number), "amendment": amendment}


def check_year(year):
    """Check that a calendar year is valid and return it.

    Unlike sessions, calendar years can be odd or even (2025 and 2026
    both have Senate floor calendars).

    Parameters
    ----------
    year : int
        Calendar year.

    Returns
    -------
    int
        The same year.

    Raises
    ------
    TypeError
        If year is not an int.
    ValueError
        If year is before 2009.
    """
    if not isinstance(year, int):
        raise TypeError(f"year must be an int, got {year!r}")
    if year < 2009:
        raise ValueError(f"No data before 2009, got {year}")
    return year


def check_law_id(law_id):
    """Return a law ID in upper case, or raise ValueError.

    Law IDs are three letters, for example "EDN" for the Education Law.
    ``get_laws()`` lists all of them.

    Parameters
    ----------
    law_id : str
        Law ID, in any case.

    Returns
    -------
    str
        The law ID in upper case.
    """
    law_id = law_id.strip().upper()
    if not LAW_ID_PATTERN.match(law_id):
        raise ValueError(f"A law ID is three letters, like 'EDN', got {law_id!r}")
    return law_id
