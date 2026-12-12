"""Client for the New York State Senate Open Legislation API."""

import logging
import os
import time
from importlib.metadata import version
from urllib.parse import quote, quote_plus

import requests

from .exceptions import (
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenLegError,
    RateLimitError,
    ServerError,
)

BASE_URL = "https://legislation.nysenate.gov/api/3"

# Which exception to raise for each HTTP status code
ERRORS = {
    400: BadRequestError,
    401: AuthenticationError,
    403: AuthenticationError,
    404: NotFoundError,
}


def hide_key(text, key):
    """Replace the API key in a piece of text with ``***``.

    The key can show up as it is, or URL-encoded (for example "+" becomes
    "%2B") if the text contains a request URL.
    """
    for form in {key, quote(key, safe=""), quote_plus(key)}:
        text = text.replace(form, "***")
    return text


class _HideKeyFilter(logging.Filter):
    """Logging filter that removes API keys from log messages.

    urllib3 (used by requests) logs every request URL at DEBUG level, and
    the URL contains the key. This filter rewrites those messages.
    """

    keys = set()

    def filter(self, record):
        message = record.getMessage()
        for key in self.keys:
            message = hide_key(message, key)
        record.msg, record.args = message, None
        return True


_HIDE_KEY_FILTER = _HideKeyFilter()
logging.getLogger("urllib3.connectionpool").addFilter(_HIDE_KEY_FILTER)


def retry_after(response):
    """Return the seconds the server asks us to wait, or 0 if it does not say.

    The Retry-After header is usually a number of seconds. It can also be
    a date; we ignore that form and fall back to our own backoff.
    """
    try:
        return float(response.headers.get("Retry-After", 0))
    except ValueError:
        return 0


class OpenLegClient:
    """Client for the NY Senate Open Legislation API.

    One client sends its requests one after another, at most one every
    ``min_interval`` seconds. Several clients that share a key do not
    coordinate with each other.

    Parameters
    ----------
    api_key : str, optional
        Your API key. If None, it is read from the NYSENATE_API_KEY
        environment variable.
    timeout : float
        Seconds to wait for a response before giving up.
    min_interval : float
        Smallest gap between two requests, in seconds.
    max_retries : int
        How many times to retry after a 429 (too many requests) or a 5xx
        (server error) response. The wait doubles each time (1, 2, 4, ...
        seconds), or follows the server's Retry-After header if it asks
        for longer.

    Raises
    ------
    AuthenticationError
        If no API key is given or found in the environment.
    """

    def __init__(self, api_key=None, timeout=30, min_interval=0.1, max_retries=3):
        self.api_key = api_key or os.environ.get("NYSENATE_API_KEY")
        if not self.api_key:
            raise AuthenticationError(
                "No API key found. Set the NYSENATE_API_KEY environment variable "
                "or pass api_key=. Get a free key at https://legislation.nysenate.gov"
            )
        _HIDE_KEY_FILTER.keys.add(self.api_key)  # keep the key out of logs
        self.session = requests.Session()
        self.session.headers["User-Agent"] = f"nysenate_openleg/{version('nysenate_openleg')}"
        self.timeout = timeout
        self.min_interval = min_interval
        self.max_retries = max_retries
        self._last_request_time = 0

    def _get(self, path, params=None):
        """Send a GET request to the API and return the parsed JSON.

        Parameters
        ----------
        path : str
            Endpoint path after BASE_URL, for example "/members/2025".
        params : dict, optional
            Query parameters. The API key is added automatically.

        Returns
        -------
        dict
            The parsed JSON response.
        """
        params = {**(params or {}), "key": self.api_key}

        for attempt in range(self.max_retries + 1):
            # 1. Throttle: wait until min_interval has passed since the last request
            wait = self.min_interval - (time.monotonic() - self._last_request_time)
            if wait > 0:
                time.sleep(wait)

            # 2. Send the request (never show the URL: it contains the key)
            try:
                r = self.session.get(
                    BASE_URL + path, params=params, timeout=self.timeout
                )
            except (requests.exceptions.ConnectionError,
                    requests.exceptions.Timeout):
                raise OpenLegError(
                    f"Could not connect to the API ({path})"
                ) from None
            except requests.exceptions.RequestException as e:
                # Other request errors (redirect loops, broken responses)
                # carry the URL with the key, so only keep their type
                raise OpenLegError(
                    f"Request failed ({path}): {type(e).__name__}"
                ) from None
            self._last_request_time = time.monotonic()

            # 3. Retry on 429 and 5xx: wait 1, 2, 4, ... seconds, then try again
            if r.status_code == 429 or r.status_code >= 500:
                if attempt < self.max_retries:
                    time.sleep(max(2 ** attempt, retry_after(r)))
                    continue
                if r.status_code == 429:
                    raise RateLimitError(
                        f"Too many requests ({path}). Try again later.",
                        status_code=429,
                    )
                raise ServerError(
                    f"Server error ({path})", status_code=r.status_code
                )

            # 4. Parse JSON
            try:
                data = r.json()
            except ValueError:
                error_class = ERRORS.get(r.status_code, OpenLegError)
                raise error_class(
                    f"The API did not return JSON ({path}, status {r.status_code})",
                    status_code=r.status_code,
                ) from None
            if not isinstance(data, dict):
                raise OpenLegError(
                    f"Unexpected response from the API ({path})",
                    status_code=r.status_code,
                )

            # 5. Raise an error if the request failed
            if r.status_code != 200 or not data.get("success", False):
                error_class = ERRORS.get(r.status_code, OpenLegError)
                message = data.get("message") or f"Request failed ({path})"
                # Never repeat the key, even if the server echoes the URL
                message = hide_key(str(message), self.api_key)
                raise error_class(
                    message,
                    status_code=r.status_code,
                    error_code=data.get("errorCode"),
                )

            # 6. Success
            return data
