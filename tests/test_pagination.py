"""Tests for pagination.py with fake pages."""

import responses

from nysenate_openleg.client import BASE_URL
from nysenate_openleg.pagination import paginate

URL = BASE_URL + "/members/2025"


def page(items, offset_start, total):
    """Build a fake list response like the API's."""
    return {
        "success": True,
        "total": total,
        "offsetStart": offset_start,
        "offsetEnd": offset_start + len(items) - 1,
        "result": {"items": items, "size": len(items)},
    }


@responses.activate
def test_walks_all_pages(client):
    responses.get(URL, json=page([1, 2], 1, 3))
    responses.get(URL, json=page([3], 3, 3))
    assert list(paginate(client, "/members/2025", limit=2)) == [1, 2, 3]
    assert len(responses.calls) == 2
    assert "offset=1" in responses.calls[0].request.url
    assert "offset=3" in responses.calls[1].request.url


@responses.activate
def test_max_results_stops_early(client):
    responses.get(URL, json=page([1, 2], 1, 3))
    assert list(paginate(client, "/members/2025", limit=2, max_results=1)) == [1]
    assert len(responses.calls) == 1


@responses.activate
def test_empty_page_stops(client):
    responses.get(URL, json=page([], 1, 0))
    assert list(paginate(client, "/members/2025")) == []
    assert len(responses.calls) == 1


def test_max_results_zero_sends_no_request():
    class Client:
        def _get(self, path, params):
            raise AssertionError("should not send a request")

    assert list(paginate(Client(), "/x", max_results=0)) == []
