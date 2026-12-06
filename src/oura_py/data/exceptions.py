"""Exception types raised by oura-py."""

from __future__ import annotations

DEFAULT_ERROR_MESSAGE = (
    "An unexpected error occurred while communicating with the Oura API."
)


class OuraPyException(Exception):
    """Base class for exceptions in this module.

    Carries optional structured context so callers can react to failures
    programmatically instead of parsing the message string.
    """

    def __init__(
        self,
        message: str = DEFAULT_ERROR_MESSAGE,
        *,
        status_code: int | None = None,
        url: str | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.url = url
        self.detail = detail


class OuraRequestException(OuraPyException):
    """Network-level failure: no response was received from the Oura API."""


class OuraTimeoutException(OuraRequestException):
    """The request timed out before the Oura API responded."""


class OuraResponseException(OuraPyException):
    """The Oura API returned a non-success response."""


class OuraAuthenticationException(OuraResponseException):
    """The request was rejected (401) or forbidden (403).

    A 401 usually means the access token is invalid or expired.
    """


class OuraNotFoundException(OuraResponseException):
    """The requested resource does not exist (404)."""


class OuraRateLimitException(OuraResponseException):
    """The Oura API rate limit was exceeded (429).

    ``retry_after`` holds the server-suggested delay in seconds when the
    response included ``Retry-After`` or ``X-RateLimit-Reset`` headers.
    """

    def __init__(
        self,
        message: str = DEFAULT_ERROR_MESSAGE,
        *,
        status_code: int | None = None,
        url: str | None = None,
        detail: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code, url=url, detail=detail)
        self.retry_after = retry_after


class OuraServerException(OuraResponseException):
    """The Oura API returned a server error (5xx)."""
