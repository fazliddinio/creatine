"""Core application class for the Creatine framework."""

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

    Create an instance, register routes and middleware, and serve
    via a WSGI server (Gunicorn) or ASGI server (Uvicorn).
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
        """Register a middleware class."""
        self._middleware.add(middleware_cls, **kwargs)

    def route(self, pattern: str, methods: Optional[List[str]] = None) -> Callable:
        """Register a route handler via decorator."""
        def wrapper(handler: Callable) -> Callable:
            self.add_route(pattern, handler, methods)
            return handler
        return wrapper

    def add_route(
        self, pattern: str, handler: Callable, methods: Optional[List[str]] = None
    ) -> None:
        """Register a route directly."""
        assert pattern not in self._routes, f"Route '{pattern}' already exists."
        self._routes[pattern] = Route(
            path_pattern=pattern, handler=handler, methods=methods
        )
        logger.debug("Registered route: %s", pattern)

    def add_exception_handler(self, handler: Callable) -> None:
        """Register a custom exception handler."""
        self._exception_handler = handler

    def _handle_exception(
        self, request: Any, response: Response, exception: Exception
    ) -> None:
        if self._exception_handler is not None:
            self._exception_handler(request, response, exception)
        else:
            raise exception

    def template(self, name: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Render a Jinja2 template."""
        if context is None:
            context = {}
        return self.templates.get_template(name).render(**context)

    def find_route(self, path: str) -> Tuple[Optional[Route], Dict[str, Any]]:
        """Find the first matching route for a path."""
        for pattern, route in self._routes.items():
            matched, kwargs = route.match(request_path=path)
            if matched is True:
                return route, kwargs
        return None, {}

    def dispatch_request(self, request: Any) -> Response:
        """Dispatch a request to the matching route handler."""
        response = Response()
        route, kwargs = self.find_route(path=request.path)
        try:
            if route is None:
                raise HTTPError(status=404)
            route.handle_request(request, response, **kwargs)
        except Exception as e:
            self._handle_exception(request, response, e)
        return response

    def session(self, base_url: str = "http://testserver") -> RequestsSession:
        """Create a test client session."""
        session = RequestsSession()
        session.mount(base_url, WSGIAdapter(self))
        return session

    def as_asgi(self) -> "Callable":
        """Return an ASGI callable for this app."""
        from .asgi import ASGIAdapter
        return ASGIAdapter(self)

    def __call__(self, environ: dict, start_response: Callable) -> Any:
        """WSGI entry point."""
        path_info = environ["PATH_INFO"]

        if request_for_static(path_info, self._static_root):
            environ["PATH_INFO"] = cut_static_root(path_info, self._static_root)
            white_noise = WhiteNoise(empty_wsgi_app(), root=self.static_dir)
            return white_noise(environ, start_response)

        return self._middleware(environ, start_response)
