"""Bills that changed in a time window (for incremental downloads)."""

import pandas as pd

from .pagination import paginate
from .tidy import updates_to_df

DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


def get_updates(client, start, end, max_results=None, raw=False):
    """Get the bills that changed between start and end, one row per bill.

    Useful for incremental downloads: fetch only the bills that changed
    since the last download, then get their details with ``get_bills``
    or ``get_bill_actions``.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    start, end : str, datetime or pandas.Timestamp
        Start and end of the time window, for example "2025-12-01".
    max_results : int, optional
        Stop after this many updates. None means all.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        Columns: print_no, session, content_type, source_time,
        processed_time.

    Raises
    ------
    ValueError
        If start is not before end.
    """
    start = pd.Timestamp(start)
    end = pd.Timestamp(end)
    if start >= end:
        raise ValueError(f"start ({start}) must be before end ({end})")

    path = f"/bills/updates/{start.strftime(DATE_FORMAT)}/{end.strftime(DATE_FORMAT)}"
    items = list(paginate(client, path, limit=1000, max_results=max_results))
    if raw:
        return items
    return updates_to_df(items)
