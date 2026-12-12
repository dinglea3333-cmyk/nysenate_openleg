"""Tests for client.py: key handling, errors, retries.

`responses` catches every request, so nothing goes to the network.
"""

import pytest
import requests
import responses

from nysenate_openleg.client import BASE_URL, OpenLegClient
from nysenate_openleg.exceptions import (
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenLegError,
    RateLimitError,
    ServerError,
)

URL = BASE_URL + "/members/2025"
OK = {"success": True, "result": {"items": []}}


def test_missing_key_gives_clear_error(monkeypatch):
    monkeypatch.delenv("NYSENATE_API_KEY", raising=False)
    with pytest.raises(AuthenticationError, match="NYSENATE_API_KEY"):
        OpenLegClient()


def test_key_from_argument_wins(monkeypatch):
    monkeypatch.setenv("NYSENATE_API_KEY", "from-env")
    assert OpenLegClient(api_key="from-arg").api_key == "from-arg"


@responses.activate
def test_key_is_sent_and_user_params_are_not_changed(client):
    responses.get(URL, json=OK)
    params = {"limit": 2}
    client._get("/members/2025", params)
    assert "key=test-key" in responses.calls[0].request.url
    assert params == {"limit": 2}


@responses.activate
def test_404_raises_not_found(client, load):
    responses.get(BASE_URL + "/bills/2025/S99999",
                  json=load("error_404.json"), status=404)
    with pytest.raises(NotFoundError) as err:
        client._get("/bills/2025/S99999")
    assert err.value.status_code == 404
    assert err.value.error_code == 11
    assert "test-key" not in str(err.value)


@pytest.mark.parametrize("status, error_class", [
    (400, BadRequestError),
    (401, AuthenticationError),
    (403, AuthenticationError),
    (418, OpenLegError),
])
@responses.activate
def test_status_codes_map_to_exceptions(client, status, error_class):
    responses.get(URL, json={"success": False, "message": "nope"}, status=status)
    with pytest.raises(error_class, match="nope"):
        client._get("/members/2025")


@responses.activate
def test_success_false_with_200_is_an_error(client):
    responses.get(URL, json={"success": False, "message": "odd"})
    with pytest.raises(OpenLegError, match="odd"):
        client._get("/members/2025")


@responses.activate
def test_non_json_response_is_an_error(client):
    responses.get(URL, body="<html>oops</html>")
    with pytest.raises(OpenLegError, match="did not return JSON"):
        client._get("/members/2025")


@responses.activate
def test_retries_server_errors_then_succeeds(client, no_sleep):
    responses.get(URL, status=503)
    responses.get(URL, status=503)
    responses.get(URL, json=OK)
    assert client._get("/members/2025") == OK
    assert len(responses.calls) == 3
    assert no_sleep == [1, 2]  # exponential backoff


@responses.activate
def test_rate_limit_gives_up_after_max_retries(client):
    responses.get(URL, status=429)
    with pytest.raises(RateLimitError):
        client._get("/members/2025")
    assert len(responses.calls) == client.max_retries + 1


@responses.activate
def test_server_error_keeps_status_code(client):
    responses.get(URL, status=502)
    with pytest.raises(ServerError) as err:
        client._get("/members/2025")
    assert err.value.status_code == 502


@responses.activate
def test_connection_error_does_not_show_key(client):
    responses.get(URL, body=requests.exceptions.ConnectionError(
        "failed: " + URL + "?key=test-key"))
    with pytest.raises(OpenLegError) as err:
        client._get("/members/2025")
    assert "test-key" not in str(err.value)
    assert err.value.__cause__ is None


@responses.activate
def test_rate_limit_waits_as_long_as_server_asks(client, no_sleep):
    responses.get(BASE_URL + "/x", status=429, headers={"Retry-After": "9"})
    responses.get(BASE_URL + "/x", json={"success": True})
    client._get("/x")
    assert no_sleep == [9]  # not our own 1 second


@responses.activate
def test_retry_after_as_a_date_falls_back_to_backoff(client, no_sleep):
    responses.get(BASE_URL + "/x", status=429,
                  headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"})
    responses.get(BASE_URL + "/x", json={"success": True})
    client._get("/x")
    assert no_sleep == [1]


@responses.activate
def test_key_echoed_by_server_is_hidden(client):
    # if the server ever puts the URL (with the key) in its message
    responses.get(BASE_URL + "/x", status=400, json={
        "success": False, "message": "Bad request: /x?key=test-key&limit=0"})
    with pytest.raises(BadRequestError) as err:
        client._get("/x")
    assert "test-key" not in str(err.value)
    assert "***" in str(err.value)


def test_hide_key_also_hides_url_encoded_key():
    from nysenate_openleg.client import hide_key

    key = "ab+c/d="
    text = "GET /x?key=ab%2Bc%2Fd%3D and ab+c/d= and ab%2Bc%2Fd%3D"
    assert hide_key(text, key) == "GET /x?key=*** and *** and ***"


@responses.activate
def test_debug_log_of_request_url_hides_key(client, caplog):
    import logging

    responses.get(BASE_URL + "/x", json={"success": True})
    with caplog.at_level(logging.DEBUG, logger="urllib3.connectionpool"):
        logging.getLogger("urllib3.connectionpool").debug(
            "GET %s", BASE_URL + "/x?key=test-key")
        client._get("/x")
    assert "test-key" not in caplog.text
    assert "***" in caplog.text


@responses.activate
def test_other_request_errors_do_not_show_key(client):
    responses.get(BASE_URL + "/x",
                  body=requests.exceptions.TooManyRedirects("url?key=test-key"))
    with pytest.raises(OpenLegError) as err:
        client._get("/x")
    assert "test-key" not in str(err.value)
    assert "TooManyRedirects" in str(err.value)


@responses.activate
def test_non_json_error_page_keeps_error_type(client):
    responses.get(BASE_URL + "/x", status=403, body="<html>Forbidden</html>")
    with pytest.raises(AuthenticationError):
        client._get("/x")


@responses.activate
def test_json_that_is_not_an_object_is_an_error(client):
    responses.get(BASE_URL + "/x", json=[1, 2, 3])
    with pytest.raises(OpenLegError, match="Unexpected"):
        client._get("/x")
