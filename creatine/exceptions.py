"""Custom HTTP exceptions for the Creatine framework.

Provides HTTPError for raising HTTP-level errors (404, 405, etc.)
with proper status codes and human-readable messages.
"""

from http import HTTPStatus
from typing import Optional


class HTTPError(Exception):
    """HTTP error with a status code and optional message.

    Raised when request handling encounters an HTTP error condition,
    such as 404 Not Found or 405 Method Not Allowed.

    Args:
        status: HTTP status code (e.g. 404, 405, 500).
        message: Optional custom error message.

    Example:
        raise HTTPError(status=404, message="Page not found")
    """

    def __init__(self, status: int, message: Optional[str] = None) -> None:
        assert isinstance(status, int), "Status should be an integer."
        self._http_status = HTTPStatus(status)
        self._message = message

    @property
    def status(self) -> int:
        """The numeric HTTP status code."""
        return self._http_status.value

    @property
    def status_phrase(self) -> str:
        """The human-readable HTTP status phrase (e.g. 'Not Found')."""
        return self._http_status.phrase

    def __str__(self) -> str:
        if self._message:
            return f"{self.status} {self.status_phrase}: {self._message}"
        return f"{self.status} {self.status_phrase}"
