"""Senate and Assembly members by legislative session."""

from .pagination import paginate
from .tidy import members_to_df
from .validators import check_chamber, check_session


def get_members(client, session, chamber=None, max_results=None, raw=False):
    """Get the members of the legislature for one session.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    session : int
        Session year, for example 2025.
    chamber : {"senate", "assembly"}, optional
        Only this chamber. None means both.
    max_results : int, optional
        Stop after this many members. None means all.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        One row per member.
    """
    path = f"/members/{check_session(session)}"
    if chamber is not None:
        path += f"/{check_chamber(chamber)}"

    items = list(paginate(client, path, {"full": "true"}, max_results=max_results))
    if raw:
        return items
    return members_to_df(items)
