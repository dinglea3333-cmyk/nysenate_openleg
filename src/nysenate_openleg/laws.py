"""New York State laws: the list of laws, the structure of a law, and section text."""

from .pagination import paginate
from .tidy import law_tree_to_df, laws_to_df
from .validators import check_law_id


def get_laws(client, raw=False):
    """Get the list of New York State laws, one row per law.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    raw : bool
        If True, return the original JSON items instead of a DataFrame.

    Returns
    -------
    pandas.DataFrame or list of dict
        Columns: law_id, name, law_type, chapter.
    """
    items = list(paginate(client, "/laws"))
    if raw:
        return items
    return laws_to_df(items)


def get_law_tree(client, law_id):
    """Get the structure of one law, one row per title, article, or section.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    law_id : str
        Three-letter law ID, for example "EDN" (see ``get_laws``).

    Returns
    -------
    pandas.DataFrame
        Columns: law_id, location_id, parent, depth, doc_type, title,
        active_date, repealed.
    """
    path = f"/laws/{check_law_id(law_id)}"
    root = client._get(path)["result"]["documents"]
    return law_tree_to_df(root)


def get_law_text(client, law_id, location_id):
    """Get the text of one part of a law, for example one section.

    Parameters
    ----------
    client : OpenLegClient
        The client that sends the requests.
    law_id : str
        Three-letter law ID, for example "EDN".
    location_id : str
        Location of the part in the law, for example "1" for section 1
        (the ``location_id`` column of ``get_law_tree``).

    Returns
    -------
    str
        The text. The API sends line breaks as the two characters
        backslash and n; they are turned into real line breaks.
    """
    path = f"/laws/{check_law_id(law_id)}/{location_id}/"
    text = client._get(path)["result"]["text"]
    return text.replace("\\n", "\n")
