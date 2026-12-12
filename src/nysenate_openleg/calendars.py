"""Senate floor calendars and the bills on them."""

from .pagination import paginate
from .tidy import calendar_entries_to_df, calendars_to_df
from .validators import check_year


def get_calendars(client, year, max_results=None, raw=False):
    """Get the Senate floor calendars of one year, one row per calendar.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    year : int
        Calendar year, for example 2025 (odd and even years both work).
    max_results : int, optional
        Stop after this many calendars. None means all.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        Columns: calendar_no, date, released, n_entries, n_supplemental,
        n_active_lists.
    """
    path = f"/calendars/{check_year(year)}"
    items = list(paginate(client, path, max_results=max_results))
    if raw:
        return items
    return calendars_to_df(items)


def get_calendar_entries(client, year, calendar_no):
    """Get the bills on one Senate floor calendar, one row per bill.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    year : int
        Calendar year, for example 2025.
    calendar_no : int
        Calendar number within the year (see ``get_calendars``).

    Returns
    -------
    pandas.DataFrame
        Columns: calendar_no, section, bill_cal_no, then the bill columns of
        ``get_bills``.
    """
    path = f"/calendars/{check_year(year)}/{int(calendar_no)}"
    calendar = client._get(path)["result"]
    return calendar_entries_to_df(calendar)
