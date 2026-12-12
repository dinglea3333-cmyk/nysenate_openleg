"""Bills: list by session, keyword search, and details of one bill."""

from .pagination import paginate
from .tidy import (
    bill_actions_to_df,
    bill_sponsors_to_df,
    bill_votes_to_df,
    bills_to_df,
)
from .validators import check_session, parse_print_no


def get_bills(client, session, max_results=None, raw=False):
    """Get all bills and resolutions of one session, one row per bill.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    session : int
        Session year, for example 2025.
    max_results : int, optional
        Stop after this many bills. None means all (more than 20,000
        bills in a session, so this takes many requests).
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        One row per bill.
    """
    path = f"/bills/{check_session(session)}"
    items = list(paginate(client, path, limit=1000, max_results=max_results))
    if raw:
        return items
    return bills_to_df(items)


def search_bills(client, term, session=None, max_results=100, raw=False):
    """Search bills by keyword, one row per bill.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    term : str
        Search term, for example "education". The API's search syntax
        (AND, OR, field:value) also works.
    session : int, optional
        Only this session. None means all sessions.
    max_results : int, optional
        Stop after this many bills (default 100). None means all.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        One row per bill, in the order the API returns them.
    """
    if session is None:
        path = "/bills/search"
    else:
        path = f"/bills/{check_session(session)}/search"
    items = list(paginate(client, path, {"term": term}, max_results=max_results))
    items = [x["result"] for x in items]  # unwrap {result, rank, highlights}
    if raw:
        return items
    return bills_to_df(items)


def get_bill_actions(client, print_no, session):
    """Get the action history of one bill, one row per action.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    print_no : str
        Bill print number, for example "S11" or "a567".
    session : int
        Session year, for example 2025.

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, step, date, chamber, action.
    """
    return bill_actions_to_df([_get_bill(client, print_no, session)])


def get_bill_votes(client, print_no, session):
    """Get the committee and floor votes on one bill, one row per member per vote.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    print_no : str
        Bill print number, for example "S11".
    session : int
        Session year, for example 2025.

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, vote_type, vote_date, committee, vote,
        member_id, full_name. ``member_id`` joins to ``get_members()``.
    """
    return bill_votes_to_df(_get_bill(client, print_no, session))


def get_bill_sponsors(client, print_no, session):
    """Get the sponsor and co-sponsors of one bill, one row per person.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    print_no : str
        Bill print number, for example "S11".
    session : int
        Session year, for example 2025.

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, role, member_id, full_name.
        ``member_id`` joins to ``get_members()``.
    """
    return bill_sponsors_to_df(_get_bill(client, print_no, session))


def _get_bill(client, print_no, session):
    """Fetch the full details of one bill (shared by the three functions above)."""
    parse_print_no(print_no)  # raises ValueError for a bad print number
    path = f"/bills/{check_session(session)}/{print_no.strip().upper()}"
    return client._get(path)["result"]
