"""Middleware system for the Creatine framework."""

from typing import Any, Callable, Type

from webob import Request


class Middleware:
    """Base middleware class.

    Subclass and override process_request / process_response to
    add custom behavior to the request/response cycle.
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    def add(self, middleware_cls: Type["Middleware"], **kwargs: Any) -> None:
        """Wrap the current app with a new middleware layer."""
        self.app = middleware_cls(self.app, **kwargs)

    def process_request(self, req: Request) -> None:
        pass

    def process_response(self, req: Request, resp: Any) -> None:
        pass

    def dispatch_request(self, request: Request) -> Any:
        self.process_request(request)
        response = self.app.dispatch_request(request)
        self.process_response(request, response)
        return response

    def __call__(self, environ: dict, start_response: Callable) -> Any:
        request = Request(environ)
        response = self.app.dispatch_request(request)
        return response(environ, start_response)
