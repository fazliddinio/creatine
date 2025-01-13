"""HTTP response wrapper for the Creatine framework."""

import json
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from webob import Response as WebObResponse


class Response:
    """HTTP response object passed to route handlers.

    Handlers set one of the content helpers (json, html, text) or
    set body/content_type directly.
    """

    def __init__(self) -> None:
        self.json: Optional[Dict[str, Any]] = None
        self.html: Optional[str] = None
        self.text: Optional[str] = None
        self.content_type: Optional[str] = None
        self.body: Optional[Union[bytes, str]] = None
        self.status_code: int = 200

    def set_body_and_content_type(self) -> None:
        if self.json is not None:
            self.body = json.dumps(self.json).encode("utf-8")
            self.content_type = "application/json"

        if self.html is not None:
            self.body = self.html.encode("utf-8")
            self.content_type = "text/html"

        if self.text is not None:
            self.body = self.text
            self.content_type = "text/plain"

    def get_headers(self) -> List[Tuple[bytes, bytes]]:
        ct = (self.content_type or "text/plain").encode("utf-8")
        return [(b"content-type", ct)]

    def __call__(self, environ: dict, start_response: Callable) -> Any:
        self.set_body_and_content_type()

        response = WebObResponse(
            body=self.body,
            content_type=self.content_type,
            status=self.status_code,
        )
        return response(environ, start_response)
