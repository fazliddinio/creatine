"""Middleware system for the Creatine framework.

Middleware classes can intercept requests before they reach handlers
and responses before they are returned to the client. Create custom
middleware by subclassing Middleware and overriding process_request
and/or process_response.
"""

from typing import Any, Callable, Type

from webob import Request


class Middleware:
    """Base middleware class.

    Subclass this and override process_request / process_response
    to add custom behavior to the request/response cycle.

    Example:
        class AuthMiddleware(Middleware):
            def process_request(self, req):
                if not req.headers.get('Authorization'):
                    raise HTTPError(status=401)

            def process_response(self, req, resp):
                resp.headers['X-Served-By'] = 'Creatine'
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    def add(self, middleware_cls: Type["Middleware"], **kwargs: Any) -> None:
        """Wrap the current app with a new middleware layer."""
        self.app = middleware_cls(self.app, **kwargs)

    def process_request(self, req: Request) -> None:
        """Called before the request is dispatched. Override in subclass."""
        pass

    def process_response(self, req: Request, resp: Any) -> None:
        """Called after the response is created. Override in subclass."""
        pass

    def dispatch_request(self, request: Request) -> Any:
        """Process request, dispatch, process response."""
        self.process_request(request)
        response = self.app.dispatch_request(request)
        self.process_response(request, response)
        return response

    def __call__(self, environ: dict, start_response: Callable) -> Any:
        """WSGI interface for the middleware chain."""
        request = Request(environ)
        response = self.app.dispatch_request(request)
        return response(environ, start_response)
