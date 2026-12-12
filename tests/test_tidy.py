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


def test_calendars_to_df(load):
    from nysenate_openleg.tidy import CALENDAR_COLUMNS, calendars_to_df

    items = load("calendars_2025.json")["result"]["items"]
    df = calendars_to_df(items)
    assert len(df) == 2
    assert list(df.columns) == list(CALENDAR_COLUMNS.values())
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_calendar_entries_to_df_keeps_section_and_bill_columns(load):
    from nysenate_openleg.tidy import calendar_entries_to_df

    calendar = load("calendar_2025_1.json")["result"]
    df = calendar_entries_to_df(calendar)
    sections = calendar["floorCalendar"]["entriesBySection"]["items"]
    assert len(df) == sum(len(b["items"]) for b in sections.values())
    assert set(df["section"]) == set(sections)
    assert list(df.columns[:3]) == ["calendar_no", "section", "bill_cal_no"]
    assert list(df.columns[3:]) == list(BILL_COLUMNS.values())


def test_laws_to_df(load):
    from nysenate_openleg.tidy import LAW_COLUMNS, laws_to_df

    df = laws_to_df(load("laws.json")["result"]["items"])
    assert len(df) == 3
    assert list(df.columns) == list(LAW_COLUMNS.values())


def count_nodes(node):
    """Count the nodes of a law tree, to check the recursive flattening."""
    return 1 + sum(count_nodes(child) for child in node["documents"]["items"])


def test_law_tree_to_df_has_every_node_once(load):
    from nysenate_openleg.tidy import law_tree_to_df

    root = load("law_tree_CMS.json")["result"]["documents"]
    df = law_tree_to_df(root)
    assert len(df) == count_nodes(root)
    assert df["parent"].isna().sum() == 1           # only the root has no parent
    assert df.loc[df["parent"].isna(), "depth"].item() == 0
    assert df["parent"].dropna().isin(df["location_id"]).all()


def test_law_tree_children_are_one_level_deeper(load):
    from nysenate_openleg.tidy import law_tree_to_df

    df = law_tree_to_df(load("law_tree_CMS.json")["result"]["documents"])
    depth_of = dict(zip(df["location_id"], df["depth"]))
    children = df.dropna(subset=["parent"])
    assert (children["depth"] == children["parent"].map(depth_of) + 1).all()


def test_bill_votes_to_df_one_row_per_member_per_vote(load):
    from nysenate_openleg.tidy import VOTE_COLUMNS, bill_votes_to_df

    bill = load("bill_S11_2025.json")["result"]
    df = bill_votes_to_df(bill)
    expected = sum(block["size"] for v in bill["votes"]["items"]
                   for block in v["memberVotes"]["items"].values())
    assert len(df) == expected
    assert list(df.columns) == VOTE_COLUMNS
    assert df.loc[df["vote_type"] == "floor", "committee"].isna().all()


def test_bill_votes_to_df_with_no_votes_keeps_columns(load):
    from nysenate_openleg.tidy import VOTE_COLUMNS, bill_votes_to_df

    bill = load("bill_S11_2025.json")["result"]
    bill["votes"] = {"items": [], "size": 0}
    df = bill_votes_to_df(bill)
    assert len(df) == 0
    assert list(df.columns) == VOTE_COLUMNS


def test_bill_sponsors_to_df_sponsor_first(load):
    from nysenate_openleg.tidy import bill_sponsors_to_df

    df = bill_sponsors_to_df(load("bill_S11_2025.json")["result"])
    assert df["role"].tolist() == ["sponsor", "cosponsor", "cosponsor"]
    assert df["member_id"].is_unique


def test_bill_votes_to_df_keeps_two_votes_on_same_day_apart(load):
    import copy

    from nysenate_openleg.tidy import bill_votes_to_df

    bill = load("bill_S11_2025.json")["result"]
    second = copy.deepcopy(bill["votes"]["items"][1])  # a floor vote
    second["sequenceNo"] = 2
    bill["votes"]["items"].append(second)
    df = bill_votes_to_df(bill)
    same_day = df[df["vote_date"] == second["voteDate"]]
    assert set(same_day["sequence_no"]) == {1, 2}
    keys = ["vote_date", "vote_type", "committee", "sequence_no", "member_id"]
    assert not df.duplicated(subset=keys).any()  # every row is one member in one vote


def test_bills_to_df_parses_mixed_timestamp_formats(load):
    # older sessions send fractional seconds, newer ones do not
    items = load("bills_2025.json")["result"]["items"]
    items[0]["publishedDateTime"] = "2023-05-02T10:00:00.82335"
    df = bills_to_df(items)
    assert pd.api.types.is_datetime64_any_dtype(df["published"])
    assert df["published"].notna().all()
