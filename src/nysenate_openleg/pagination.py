"""Pagination over list endpoints of the Open Legislation API."""


def paginate(client, path, params=None, limit=100, max_results=None):
    """Yield items one at a time from a paginated list endpoint.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    path : str
        Endpoint path, for example "/members/2025".
    params : dict, optional
        Extra query parameters.
    limit : int
        Number of items per request (page size).
    max_results : int, optional
        Stop after this many items. None means all items.

    Yields
    ------
    dict
        One item from the "items" list of each page.
    """
    if max_results is not None and max_results < 1:  # asked for nothing
        return
    offset = 1  # the API counts from 1, not 0
    count = 0
    while True:
        data = client._get(path, {**(params or {}), "limit": limit, "offset": offset})
        items = data["result"]["items"]
        if not items:  # empty page: nothing left
            return

        for item in items:
            yield item
            count += 1
            if max_results is not None and count >= max_results:
                return

        if data["offsetEnd"] >= data["total"]:  # read the last item
            return
        offset += limit
