"""Custom exceptions raised by the nysenate_openleg client."""


class OpenLegError(Exception):
    """Base class for all errors raised by nysenate_openleg."""

    def __init__(self, message, status_code=None, error_code=None):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class AuthenticationError(OpenLegError):
    """The API key is missing or not valid (HTTP 401 or 403)."""


class NotFoundError(OpenLegError):
    """The requested resource does not exist (HTTP 404)."""


class BadRequestError(OpenLegError):
    """The request parameters are not valid (HTTP 400)."""


class RateLimitError(OpenLegError):
    """Too many requests were sent in a short time (HTTP 429)."""


class ServerError(OpenLegError):
    """The API server had an error (HTTP 5xx)."""
