"""Tests for tidy.py: saved JSON in, DataFrame out. No network needed."""

import pandas as pd

from nysenate_openleg.tidy import (
    ACTION_COLUMNS,
    BILL_COLUMNS,
    COMMITTEE_MEMBER_COLUMNS,
    MEMBER_COLUMNS,
    UPDATE_COLUMNS,
    bill_actions_to_df,
    bills_to_df,
    committee_members_to_df,
    committees_to_df,
    members_to_df,
    updates_to_df,
)


def test_members_to_df(load):
    items = load("members_2025_senate.json")["result"]["items"]
    df = members_to_df(items)
    assert len(df) == 3
    assert list(df.columns) == list(MEMBER_COLUMNS.values())
    assert set(df["chamber"]) == {"senate"}
    assert df["member_id"].dtype == "int64"


def test_committees_to_df_counts_members(load):
    items = load("committees_2025_senate.json")["result"]["items"]
    df = committees_to_df(items)
    assert len(df) == 2
    assert df["n_members"].tolist() == [
        len(c["committeeMembers"]["items"]) for c in items
    ]


def test_committee_members_to_df_one_row_per_member(load):
    items = load("committees_2025_senate.json")["result"]["items"]
    df = committee_members_to_df(items)
    total = sum(len(c["committeeMembers"]["items"]) for c in items)
    assert len(df) == total
    assert list(df.columns) == list(COMMITTEE_MEMBER_COLUMNS.values())
    # the committee name from the outer level is copied to every row
    assert set(df["committee"]) == {c["name"] for c in items}
    assert "chair_person" in set(df["title"])


def test_bills_to_df_types(load):
    items = load("bills_2025.json")["result"]["items"]
    df = bills_to_df(items)
    assert len(df) == 2
    assert list(df.columns) == list(BILL_COLUMNS.values())
    assert pd.api.types.is_datetime64_any_dtype(df["status_date"])
    assert pd.api.types.is_datetime64_any_dtype(df["published"])
    assert df["sponsor_id"].dtype == "Int64"


def test_bills_to_df_missing_sponsor_stays_integer(load):
    items = load("bills_2025.json")["result"]["items"]
    items[0]["sponsor"] = None
    df = bills_to_df(items)
    assert df["sponsor_id"].isna().iloc[0]
    assert df["sponsor_id"].dtype == "Int64"


def test_bills_to_df_works_on_unwrapped_search_results(load):
    items = load("bills_search.json")["result"]["items"]
    df = bills_to_df([x["result"] for x in items])
    assert len(df) == 2
    assert df["print_no"].notna().all()


def test_bill_actions_to_df(load):
    bill = load("bill_S11_2025.json")["result"]
    df = bill_actions_to_df([bill])
    assert len(df) == len(bill["actions"]["items"])
    assert list(df.columns) == list(ACTION_COLUMNS.values())
    assert set(df["print_no"]) == {"S11"}
    assert df["step"].tolist() == sorted(df["step"])


def test_updates_to_df(load):
    items = load("updates_2025-12-01.json")["result"]["items"]
    df = updates_to_df(items)
    assert len(df) == 3
    assert list(df.columns) == list(UPDATE_COLUMNS.values())
    assert pd.api.types.is_datetime64_any_dtype(df["source_time"])
