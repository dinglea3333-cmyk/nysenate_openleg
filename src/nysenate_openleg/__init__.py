"""nysenate_openleg: a Python client for the NY State Senate Open Legislation API.

Example
-------
>>> from nysenate_openleg import OpenLegClient, get_members
>>> client = OpenLegClient()          # reads NYSENATE_API_KEY
>>> senators = get_members(client, 2025, chamber="senate")
"""

from importlib.metadata import version

from .bills import (
    get_bill_actions,
    get_bill_sponsors,
    get_bill_votes,
    get_bills,
    search_bills,
)
from .calendars import get_calendar_entries, get_calendars
from .client import OpenLegClient
from .committees import get_committee_members, get_committees
from .exceptions import (
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenLegError,
    RateLimitError,
    ServerError,
)
from .laws import get_law_text, get_law_tree, get_laws
from .members import get_members
from .updates import get_updates

__version__ = version("nysenate_openleg")

__all__ = [
    "OpenLegClient",
    "get_members",
    "get_committees",
    "get_committee_members",
    "get_bills",
    "search_bills",
    "get_bill_actions",
    "get_bill_votes",
    "get_bill_sponsors",
    "get_updates",
    "get_calendars",
    "get_calendar_entries",
    "get_laws",
    "get_law_tree",
    "get_law_text",
    "OpenLegError",
    "AuthenticationError",
    "BadRequestError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
]
