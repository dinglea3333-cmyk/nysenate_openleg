"""Committees and committee membership by legislative session.

The API has committee data for the Senate only.
"""

from .pagination import paginate
from .tidy import committee_members_to_df, committees_to_df
from .validators import check_chamber, check_session


def _fetch_committees(client, session, chamber):
    """Return the raw committee items (with members) for one session."""
    session = check_session(session)
    chamber = check_chamber(chamber)
    if chamber != "senate":
        raise ValueError(
            "The Open Legislation API has committee data for the Senate only. "
            "Use chamber='senate'."
        )
    path = f"/committees/{session}/{chamber}"
    return list(paginate(client, path, {"full": "true"}))


def get_committees(client, session, chamber="senate", raw=False):
    """Get the committees for one session, one row per committee.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    session : int
        Session year, for example 2025.
    chamber : {"senate"}
        The API has committee data for the Senate only.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        One row per committee.
    """
    items = _fetch_committees(client, session, chamber)
    if raw:
        return items
    return committees_to_df(items)


def get_committee_members(client, session, chamber="senate"):
    """Get the members of every committee, one row per committee member.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    session : int
        Session year, for example 2025.
    chamber : {"senate"}
        The API has committee data for the Senate only.

    Returns
    -------
    pandas.DataFrame
        Columns: committee, member_id, full_name, title, rank.
        Joins to ``get_members()`` on ``member_id``.
    """
    items = _fetch_committees(client, session, chamber)
    return committee_members_to_df(items)
