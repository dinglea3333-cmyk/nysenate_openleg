"""Tests for the user-facing functions, with saved responses."""

import pytest
import responses

from nysenate_openleg.bills import get_bill_actions, get_bills, search_bills
from nysenate_openleg.client import BASE_URL
from nysenate_openleg.committees import get_committee_members, get_committees
from nysenate_openleg.members import get_members
from nysenate_openleg.updates import get_updates


@responses.activate
def test_get_members(client, load):
    responses.get(BASE_URL + "/members/2025/senate",
                  json=load("members_2025_senate.json"))
    df = get_members(client, 2025, chamber="Senate")
    assert len(df) == 3
    assert "full=true" in responses.calls[0].request.url


@responses.activate
def test_get_members_raw_returns_json_items(client, load):
    data = load("members_2025_senate.json")
    responses.get(BASE_URL + "/members/2025", json=data)
    assert get_members(client, 2025, raw=True) == data["result"]["items"]


def test_bad_session_fails_before_any_request(client):
    # no responses registered: a request would fail with ConnectionError
    with pytest.raises(ValueError):
        get_members(client, 2024)


@responses.activate
def test_get_committees_and_members(client, load):
    responses.get(BASE_URL + "/committees/2025/senate",
                  json=load("committees_2025_senate.json"))
    assert len(get_committees(client, 2025)) == 2
    assert len(get_committee_members(client, 2025)) > 2


def test_get_committees_assembly_is_not_available(client):
    with pytest.raises(ValueError, match="Senate only"):
        get_committees(client, 2025, chamber="assembly")


@responses.activate
def test_get_bills(client, load):
    responses.get(BASE_URL + "/bills/2025", json=load("bills_2025.json"))
    assert len(get_bills(client, 2025, max_results=2)) == 2


@responses.activate
def test_search_bills_unwraps_results(client, load):
    responses.get(BASE_URL + "/bills/2025/search", json=load("bills_search.json"))
    df = search_bills(client, "education", session=2025, max_results=2)
    assert len(df) == 2
    assert "term=education" in responses.calls[0].request.url


@responses.activate
def test_get_bill_actions_normalizes_print_no(client, load):
    responses.get(BASE_URL + "/bills/2025/S11", json=load("bill_S11_2025.json"))
    df = get_bill_actions(client, " s11 ", 2025)
    assert len(df) > 0
    assert set(df["print_no"]) == {"S11"}


def test_get_bill_actions_rejects_bad_print_no(client):
    with pytest.raises(ValueError):
        get_bill_actions(client, "X1", 2025)


@responses.activate
def test_get_updates_builds_date_path(client, load):
    path = "/bills/updates/2025-12-01T00:00:00/2025-12-02T00:00:00"
    responses.get(BASE_URL + path, json=load("updates_2025-12-01.json"))
    df = get_updates(client, "2025-12-01", "2025-12-02")
    assert len(df) == 3


def test_get_updates_rejects_reversed_dates(client):
    with pytest.raises(ValueError, match="before"):
        get_updates(client, "2025-12-02", "2025-12-01")
