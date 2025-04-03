"""ASGI adapter for the Creatine framework.

Allows running under ASGI servers like Uvicorn, with support
for both sync and async route handlers.
"""

import inspect
from typing import Any, Callable, Dict

from .exceptions import HTTPError
from .response import Response


class ASGIRequest:
    """Lightweight request object built from an ASGI scope."""

    def __init__(self, scope: Dict[str, Any], body: bytes = b"") -> None:
        self._scope = scope
        self._body = body

    @property
    def method(self) -> str:
        return self._scope.get("method", "GET")

    @property
    def path(self) -> str:
        return self._scope.get("path", "/")

    @property
    def query_string(self) -> str:
        return self._scope.get("query_string", b"").decode("utf-8")

    @property
    def url(self) -> str:
        scheme = self._scope.get("scheme", "http")
        host = "localhost"
        for header_name, header_value in self._scope.get("headers", []):
            if header_name == b"host":
                host = header_value.decode("utf-8")
                break
        return f"{scheme}://{host}{self.path}"

    @property
    def body(self) -> bytes:
        return self._body


class ASGIAdapter:
    """Wraps a Creatine app to support the ASGI protocol."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(
        self, scope: Dict[str, Any], receive: Callable, send: Callable
    ) -> None:
        if scope["type"] == "http":
            await self._handle_http(scope, receive, send)

    async def _handle_http(
        self, scope: Dict[str, Any], receive: Callable, send: Callable
    ) -> None:
        body = b""
        while True:
            message = await receive()
            body += message.get("body", b"")
            if not message.get("more_body", False):
                break

        request = ASGIRequest(scope, body)
        response = Response()

        route, kwargs = self.app.find_route(path=request.path)

        try:
            if route is None:
                raise HTTPError(status=404)

            handler = route.resolve_handler(request)

            if inspect.iscoroutinefunction(handler):
                await handler(request, response, **kwargs)
            else:
                handler(request, response, **kwargs)

        except Exception as e:
            self.app._handle_exception(request, response, e)

        response.set_body_and_content_type()

        body_bytes = response.body
        if isinstance(body_bytes, str):
            body_bytes = body_bytes.encode("utf-8")
        if body_bytes is None:
            body_bytes = b""

        await send({
            "type": "http.response.start",
            "status": response.status_code,
            "headers": response.get_headers(),
        })

        await send({
            "type": "http.response.body",
            "body": body_bytes,
        })
