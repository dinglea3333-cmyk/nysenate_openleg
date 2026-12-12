"""Turn nested JSON from the API into tidy pandas DataFrames.

These functions do not send requests: list of dicts in, DataFrame out.
That makes them easy to test with saved JSON files.
"""

import pandas as pd

# Original field name -> column name shown to the user
MEMBER_COLUMNS = {
    "memberId": "member_id",
    "fullName": "full_name",
    "person.firstName": "first_name",
    "person.lastName": "last_name",
    "chamber": "chamber",
    "districtCode": "district",
    "sessionYear": "session",
    "incumbent": "incumbent",
    "person.email": "email",
}


def members_to_df(items):
    """Convert a list of member items into a DataFrame, one row per member.

    Parameters
    ----------
    items : list of dict
        Member items from the API (requested with ``full=true``).

    Returns
    -------
    pandas.DataFrame
        Columns: member_id, full_name, first_name, last_name, chamber,
        district, session, incumbent, email.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(MEMBER_COLUMNS))  # keep only these columns
    df = df.rename(columns=MEMBER_COLUMNS)
    df["chamber"] = df["chamber"].str.lower()  # 'SENATE' -> 'senate'
    return df


COMMITTEE_COLUMNS = {
    "name": "committee",
    "chamber": "chamber",
    "sessionYear": "session",
    "location": "location",
    "meetDay": "meet_day",
    "meetTime": "meet_time",
}


def committees_to_df(items):
    """Convert a list of committee items into a DataFrame, one row per committee.

    Parameters
    ----------
    items : list of dict
        Committee items from the API (requested with ``full=true``).

    Returns
    -------
    pandas.DataFrame
        Columns: committee, chamber, session, location, meet_day, meet_time,
        n_members.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(COMMITTEE_COLUMNS)).rename(columns=COMMITTEE_COLUMNS)
    df["n_members"] = [len(c["committeeMembers"]["items"]) for c in items]
    df["chamber"] = df["chamber"].str.lower()
    return df


COMMITTEE_MEMBER_COLUMNS = {
    "name": "committee",
    "memberId": "member_id",
    "fullName": "full_name",
    "title": "title",
    "sequenceNo": "rank",
}


def committee_members_to_df(items):
    """Convert committee items into a DataFrame, one row per committee member.

    The nested member list of each committee becomes rows, and the
    committee name is copied to each row, so the result joins to
    ``get_members()`` on ``member_id``.

    Parameters
    ----------
    items : list of dict
        Committee items from the API (requested with ``full=true``).

    Returns
    -------
    pandas.DataFrame
        Columns: committee, member_id, full_name, title, rank.
    """
    df = pd.json_normalize(
        items,
        record_path=["committeeMembers", "items"],
        meta=["name"],
    )
    df = df.reindex(columns=list(COMMITTEE_MEMBER_COLUMNS)).rename(
        columns=COMMITTEE_MEMBER_COLUMNS
    )
    df["title"] = df["title"].str.lower()  # 'CHAIR_PERSON' -> 'chair_person'
    return df


BILL_COLUMNS = {
    "basePrintNo": "print_no",
    "session": "session",
    "billType.chamber": "chamber",
    "title": "title",
    "sponsor.member.memberId": "sponsor_id",
    "sponsor.member.fullName": "sponsor_name",
    "status.statusDesc": "status",
    "status.actionDate": "status_date",
    "status.committeeName": "committee",
    "publishedDateTime": "published",
    "signed": "signed",
    "vetoed": "vetoed",
    "adopted": "adopted",
}


def bills_to_df(items):
    """Convert a list of bill items into a DataFrame, one row per bill.

    Parameters
    ----------
    items : list of dict
        Bill items from the API (bill list, search results after
        unwrapping, or single bills).

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, chamber, title, sponsor_id,
        sponsor_name, status, status_date, committee, published, signed,
        vetoed, adopted. ``sponsor_id`` joins to ``get_members()``.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(BILL_COLUMNS)).rename(columns=BILL_COLUMNS)
    df["chamber"] = df["chamber"].str.lower()
    # some resolutions have no sponsor; Int64 keeps whole numbers with missing values
    df["sponsor_id"] = df["sponsor_id"].astype("Int64")
    df["status_date"] = pd.to_datetime(df["status_date"])
    df["published"] = pd.to_datetime(df["published"])
    return df


ACTION_COLUMNS = {
    "billId.basePrintNo": "print_no",
    "billId.session": "session",
    "sequenceNo": "step",
    "date": "date",
    "chamber": "chamber",
    "text": "action",
}


def bill_actions_to_df(items):
    """Convert bill items into a DataFrame, one row per action of each bill.

    Each action already carries its bill ID, so no ``meta`` is needed.

    Parameters
    ----------
    items : list of dict
        Bill items from the API.

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, step, date, chamber, action.
        Joins to ``bills_to_df()`` on print_no and session.
    """
    df = pd.json_normalize(items, record_path=["actions", "items"])
    df = df.reindex(columns=list(ACTION_COLUMNS)).rename(columns=ACTION_COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["chamber"] = df["chamber"].str.lower()
    return df


UPDATE_COLUMNS = {
    "id.basePrintNo": "print_no",
    "id.session": "session",
    "contentType": "content_type",
    "sourceDateTime": "source_time",
    "processedDateTime": "processed_time",
}


def updates_to_df(items):
    """Convert a list of update items into a DataFrame, one row per update.

    Parameters
    ----------
    items : list of dict
        Update items from the API.

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, content_type, source_time,
        processed_time.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(UPDATE_COLUMNS)).rename(columns=UPDATE_COLUMNS)
    df["source_time"] = pd.to_datetime(df["source_time"])
    df["processed_time"] = pd.to_datetime(df["processed_time"])
    return df
