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
    df["chamber"] = df["chamber"].astype("str").str.lower()  # 'SENATE' -> 'senate'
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
    df["chamber"] = df["chamber"].astype("str").str.lower()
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
    df["title"] = df["title"].astype("str").str.lower()  # 'CHAIR_PERSON' -> 'chair_person'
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
    df["chamber"] = df["chamber"].astype("str").str.lower()
    # some resolutions have no sponsor; Int64 keeps whole numbers with missing values
    df["sponsor_id"] = df["sponsor_id"].astype("Int64")
    df["status_date"] = pd.to_datetime(df["status_date"], format="ISO8601")
    df["published"] = pd.to_datetime(df["published"], format="ISO8601")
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
    df["date"] = pd.to_datetime(df["date"], format="ISO8601")
    df["chamber"] = df["chamber"].astype("str").str.lower()
    return df


VOTE_COLUMNS = [
    "print_no", "session", "version", "vote_type", "vote_date",
    "committee", "sequence_no", "vote", "member_id", "full_name",
]


def bill_votes_to_df(bill):
    """Convert the votes of one bill into a DataFrame, one row per member per vote.

    Each vote groups its members in a dict keyed by vote code ("AYE",
    "NAY", "EXC" for excused, ...), so we loop over the votes, then over
    the codes, then over the members.

    Parameters
    ----------
    bill : dict
        One bill from the API (the "result" of a single-bill request).

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, version (the amendment voted on, ""
        for the original), vote_type ("committee" or "floor"), vote_date,
        committee (None for floor votes), sequence_no (1 for the first vote
        of that type on that day, 2 for a second one, ...), vote ("aye", "nay",
        "ayewr" for aye with reservations, "exc" for excused, "abs" for
        absent, ...), member_id, full_name. Empty if the bill has no votes.
    """
    rows = []
    for vote in bill["votes"]["items"]:
        committee = vote["committee"]["name"] if vote["committee"] else None
        for code, block in vote["memberVotes"]["items"].items():
            for member in block["items"]:
                rows.append({
                    "print_no": bill["basePrintNo"],
                    "session": bill["session"],
                    "version": vote["version"],
                    "vote_type": vote["voteType"].lower(),
                    "vote_date": vote["voteDate"],
                    "committee": committee,
                    "sequence_no": vote["sequenceNo"],
                    "vote": code.lower(),
                    "member_id": member["memberId"],
                    "full_name": member["fullName"],
                })
    df = pd.DataFrame(rows, columns=VOTE_COLUMNS)
    df["vote_date"] = pd.to_datetime(df["vote_date"], format="ISO8601")
    return df


SPONSOR_COLUMNS = ["print_no", "session", "role", "member_id", "full_name"]


def bill_sponsors_to_df(bill):
    """Convert the sponsors of one bill into a DataFrame, one row per sponsor.

    The sponsor comes first, then the co-sponsors and multi-sponsors of the
    active version of the bill (amendments can add or drop co-sponsors).

    Parameters
    ----------
    bill : dict
        One bill from the API (the "result" of a single-bill request).

    Returns
    -------
    pandas.DataFrame
        Columns: print_no, session, role ("sponsor", "cosponsor", or
        "multisponsor"), member_id, full_name. Budget bills are introduced
        by the budget committee, not by a member, so they can have no rows.
    """
    version = bill["amendments"]["items"][bill["activeVersion"]]
    people = []
    if bill["sponsor"] and bill["sponsor"].get("member"):
        people.append(("sponsor", bill["sponsor"]["member"]))
    people += [("cosponsor", m) for m in version["coSponsors"]["items"]]
    people += [("multisponsor", m) for m in version["multiSponsors"]["items"]]
    rows = [
        {
            "print_no": bill["basePrintNo"],
            "session": bill["session"],
            "role": role,
            "member_id": m["memberId"],
            "full_name": m["fullName"],
        }
        for role, m in people
    ]
    return pd.DataFrame(rows, columns=SPONSOR_COLUMNS)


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
    df["source_time"] = pd.to_datetime(df["source_time"], format="ISO8601")
    df["processed_time"] = pd.to_datetime(df["processed_time"], format="ISO8601")
    return df


CALENDAR_COLUMNS = {
    "calendarNumber": "calendar_no",
    "calDate": "date",
    "floorCalendar.releaseDateTime": "released",
    "floorCalendar.totalEntries": "n_entries",
    "supplementalCalendars.size": "n_supplemental",
    "activeLists.size": "n_active_lists",
}


def calendars_to_df(items):
    """Convert a list of calendar items into a DataFrame, one row per calendar.

    Parameters
    ----------
    items : list of dict
        Calendar summary items from the API.

    Returns
    -------
    pandas.DataFrame
        Columns: calendar_no, date, released, n_entries, n_supplemental,
        n_active_lists.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(CALENDAR_COLUMNS)).rename(columns=CALENDAR_COLUMNS)
    df["date"] = pd.to_datetime(df["date"], format="ISO8601")
    df["released"] = pd.to_datetime(df["released"], format="ISO8601")
    return df


def calendar_entries_to_df(calendar):
    """Convert one floor calendar into a DataFrame, one row per bill on it.

    The bills are grouped in a dict keyed by section name (for example
    "THIRD_READING"), so ``record_path`` cannot be used: we loop over the
    sections and keep each section name. Each entry has the same fields as
    a bill, so ``bills_to_df`` does the flattening.

    Parameters
    ----------
    calendar : dict
        One calendar from the API (the "result" of a single-calendar request).

    Returns
    -------
    pandas.DataFrame
        Columns: calendar_no, section, bill_cal_no, then the columns of
        ``bills_to_df``. Joins to ``get_bills()`` on print_no and session.
    """
    sections = calendar["floorCalendar"]["entriesBySection"]["items"]
    entries, section_names = [], []
    for section, block in sections.items():
        for entry in block["items"]:
            entries.append(entry)
            section_names.append(section)
    df = bills_to_df(entries)
    df.insert(0, "calendar_no", calendar["calendarNumber"])
    df.insert(1, "section", section_names)
    df.insert(2, "bill_cal_no", [e.get("billCalNo") for e in entries])
    return df


LAW_COLUMNS = {
    "lawId": "law_id",
    "name": "name",
    "lawType": "law_type",
    "chapter": "chapter",
}


def laws_to_df(items):
    """Convert a list of law items into a DataFrame, one row per law.

    Parameters
    ----------
    items : list of dict
        Law items from the API.

    Returns
    -------
    pandas.DataFrame
        Columns: law_id, name, law_type, chapter.
    """
    df = pd.json_normalize(items)
    df = df.reindex(columns=list(LAW_COLUMNS)).rename(columns=LAW_COLUMNS)
    df["law_type"] = df["law_type"].astype("str").str.lower()
    return df


def law_tree_to_df(root):
    """Convert a law tree into a DataFrame, one row per node.

    A law is a tree (law -> titles -> articles -> sections) whose depth
    differs from law to law, so a recursive function walks it: it records
    the node, then calls itself on each child. Sections have no children,
    which ends the recursion.

    Parameters
    ----------
    root : dict
        The "documents" part of a law tree from the API.

    Returns
    -------
    pandas.DataFrame
        Columns: law_id, location_id, parent, depth, doc_type, title,
        active_date, repealed. ``parent`` is the location_id of the parent
        node (None for the root).
    """
    rows = []

    def walk(node, depth, parent):
        rows.append({
            "law_id": node["lawId"],
            "location_id": node["locationId"],
            "parent": parent,
            "depth": depth,
            "doc_type": node["docType"].lower(),
            "title": node["title"],
            "active_date": node["activeDate"],
            "repealed": node["repealed"],
        })
        for child in node["documents"]["items"]:
            walk(child, depth + 1, node["locationId"])

    walk(root, 0, None)
    df = pd.DataFrame(rows)
    df["active_date"] = pd.to_datetime(df["active_date"], format="ISO8601")
    return df
