"""ASGI adapter for the Creatine framework.

Allows the framework to run under ASGI servers like Uvicorn,
supporting both sync and async route handlers.

Usage:
    # app.py
    from creatine import Creatine

    app = Creatine()
    asgi_app = app.as_asgi()

    # Run with: uvicorn app:asgi_app
"""

import inspect
from typing import Any, Callable, Dict

from .exceptions import HTTPError
from .response import Response


class ASGIRequest:
    """Lightweight request object built from an ASGI scope.

    Mimics the interface of WebOb's Request so that route handlers
    work with both WSGI and ASGI without changes.
    """

    def __init__(self, scope: Dict[str, Any], body: bytes = b"") -> None:
        self._scope = scope
        self._body = body

    @property
    def method(self) -> str:
        """HTTP method (GET, POST, etc.)."""
        return self._scope.get("method", "GET")

    @property
    def path(self) -> str:
        """Request path (e.g. '/users/42')."""
        return self._scope.get("path", "/")

    @property
    def query_string(self) -> str:
        """Raw query string without the leading '?'."""
        return self._scope.get("query_string", b"").decode("utf-8")

    @property
    def url(self) -> str:
        """Full reconstructed URL."""
        scheme = self._scope.get("scheme", "http")
        host = "localhost"
        for header_name, header_value in self._scope.get("headers", []):
            if header_name == b"host":
                host = header_value.decode("utf-8")
                break
        return f"{scheme}://{host}{self.path}"

    @property
    def body(self) -> bytes:
        """Raw request body."""
        return self._body


class ASGIAdapter:
    """Wraps a Creatine app to support the ASGI protocol.

    Handles HTTP requests by reading the ASGI scope/body, dispatching
    to the appropriate route handler (sync or async), and sending the
    response back through the ASGI interface.
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Dict[str, Any],
        receive: Callable,
        send: Callable,
    ) -> None:
        """ASGI entry point."""
        if scope["type"] == "http":
            await self._handle_http(scope, receive, send)

    async def _handle_http(
        self,
        scope: Dict[str, Any],
        receive: Callable,
        send: Callable,
    ) -> None:
        """Handle a single HTTP request via ASGI."""
        # Read full request body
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

            # Support both async and sync handlers
            if inspect.iscoroutinefunction(handler):
                await handler(request, response, **kwargs)
            else:
                handler(request, response, **kwargs)

        except Exception as e:
            self.app._handle_exception(request, response, e)

        # Prepare and send the ASGI response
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
