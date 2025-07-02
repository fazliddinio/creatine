"""Core application class for the Creatine framework.

The Creatine class is the main entry point. It handles routing,
middleware, templates, static files, and provides both WSGI and
ASGI interfaces.
"""

import logging
import os
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

from jinja2 import Environment, FileSystemLoader
from requests import Session as RequestsSession
from whitenoise import WhiteNoise
from wsgiadapter import WSGIAdapter

from .exceptions import HTTPError
from .middleware import Middleware
from .route import Route
from .response import Response
from .utils import empty_wsgi_app, cut_static_root, request_for_static

logger = logging.getLogger("creatine")


class Creatine:
    """The main application class.

    Create an instance, register routes and middleware, and serve it
    via a WSGI server (Gunicorn) or ASGI server (Uvicorn).

    Args:
        templates_dir: Directory for Jinja2 templates (default: 'templates').
        static_dir: Directory for static files (default: 'static').

    Example:
        app = Creatine()

        @app.route("/")
        def home(req, resp):
            resp.text = "Hello, World!"
    """

    def __init__(
        self,
        templates_dir: str = "templates",
        static_dir: str = "static",
    ) -> None:
        self.templates = Environment(
            loader=FileSystemLoader(os.path.abspath(templates_dir)),
            autoescape=["html", "xml"],
        )
        self.static_dir = os.path.abspath(static_dir)
        self._static_root = "/static"
        self._routes: Dict[str, Route] = {}
        self._exception_handler: Optional[Callable] = None
        self._middleware = Middleware(self)

    def add_middleware(self, middleware_cls: Type[Middleware], **kwargs: Any) -> None:
        """Register a middleware class to the middleware chain.

        Middleware is applied in LIFO order — the last added middleware
        processes requests first.
        """
        self._middleware.add(middleware_cls, **kwargs)

    def route(
        self, pattern: str, methods: Optional[List[str]] = None
    ) -> Callable:
        """Decorator that registers a route handler.

        Args:
            pattern: URL pattern (e.g. '/users/{id:d}').
            methods: Allowed HTTP methods (default: all).

        Example:
            @app.route("/greeting/{name}")
            def greeting(req, resp, name):
                resp.text = f"Hello, {name}"
        """
        def wrapper(handler: Callable) -> Callable:
            self.add_route(pattern, handler, methods)
            return handler
        return wrapper

    def add_route(
        self,
        pattern: str,
        handler: Callable,
        methods: Optional[List[str]] = None,
    ) -> None:
        """Register a route handler without a decorator.

        Args:
            pattern: URL pattern string.
            handler: Handler function or class.
            methods: Allowed HTTP methods.

        Raises:
            AssertionError: If the pattern is already registered.
        """
        assert pattern not in self._routes, f"Route '{pattern}' already exists."
        self._routes[pattern] = Route(
            path_pattern=pattern, handler=handler, methods=methods
        )
        logger.debug("Registered route: %s", pattern)

    def add_exception_handler(self, handler: Callable) -> None:
        """Register a custom exception handler.

        The handler receives (request, response, exception) and should
        set the response body/status appropriately.
        """
        self._exception_handler = handler

    def _handle_exception(
        self, request: Any, response: Response, exception: Exception
    ) -> None:
        """Dispatch an exception to the registered handler, or re-raise."""
        if self._exception_handler is not None:
            self._exception_handler(request, response, exception)
        else:
            raise exception

    def template(
        self, name: str, context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Render a Jinja2 template by name.

        Args:
            name: Template filename (e.g. 'index.html').
            context: Variables to pass to the template.

        Returns:
            Rendered HTML string.
        """
        if context is None:
            context = {}
        return self.templates.get_template(name).render(**context)

    def dispatch_request(self, request: Any) -> Response:
        """Find a matching route and dispatch the request to its handler."""
        response = Response()

        route, kwargs = self.find_route(path=request.path)

        try:
            if route is None:
                raise HTTPError(status=404)

            route.handle_request(request, response, **kwargs)
        except Exception as e:
            self._handle_exception(request, response, e)

        return response

    def find_route(
        self, path: str
    ) -> Tuple[Optional[Route], Dict[str, Any]]:
        """Find the first route that matches the given path.

        Returns:
            A tuple of (route, kwargs). Route is None if no match found.
        """
        for pattern, route in self._routes.items():
            matched, kwargs = route.match(request_path=path)
            if matched is True:
                return route, kwargs

        return None, {}

    def session(self, base_url: str = "http://testserver") -> RequestsSession:
        """Create a test HTTP client that sends requests to this app.

        Based on the Requests library. Useful for unit testing.

        Args:
            base_url: Base URL for the test server.

        Returns:
            A Requests Session wired to this WSGI app.
        """
        session = RequestsSession()
        session.mount(base_url, WSGIAdapter(self))
        return session

    def as_asgi(self) -> "Callable":
        """Return an ASGI-compatible callable for this app.

        Use with an ASGI server like Uvicorn:
            asgi_app = app.as_asgi()
            # then run: uvicorn app:asgi_app
        """
        from .asgi import ASGIAdapter
        return ASGIAdapter(self)

    def __call__(
        self, environ: dict, start_response: Callable
    ) -> Any:
        """WSGI interface — route static files or dispatch to middleware."""
        path_info = environ["PATH_INFO"]

        if request_for_static(path_info, self._static_root):
            environ["PATH_INFO"] = cut_static_root(path_info, self._static_root)
            white_noise = WhiteNoise(empty_wsgi_app(), root=self.static_dir)
            return white_noise(environ, start_response)

        return self._middleware(environ, start_response)
