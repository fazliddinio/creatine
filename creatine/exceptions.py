"""Custom HTTP exceptions for the Creatine framework."""

from http import HTTPStatus
from typing import Optional


class HTTPError(Exception):
    """HTTP error with a status code and optional message.

    Args:
        status: HTTP status code (e.g. 404, 405, 500).
        message: Optional custom error message.
    """

    def __init__(self, status: int, message: Optional[str] = None) -> None:
        assert isinstance(status, int), "Status should be an integer."
        self._http_status = HTTPStatus(status)
        self._message = message

    @property
    def status(self) -> int:
        return self._http_status.value

    @property
    def status_phrase(self) -> str:
        return self._http_status.phrase

    def __str__(self) -> str:
        if self._message:
            return f"{self.status} {self.status_phrase}: {self._message}"
        return f"{self.status} {self.status_phrase}"
