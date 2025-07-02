"""Route matching and request dispatch for the Creatine framework.

Each Route matches a URL pattern and dispatches to a handler
(function or class). Supports parameterized URLs via the `parse` library.
"""

import inspect
from http import HTTPStatus
from typing import Any, Callable, Dict, List, Optional, Tuple, Type, Union

from parse import parse

from .exceptions import HTTPError

ALL_HTTP_METHODS: Tuple[str, ...] = (
    'GET', 'HEAD', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH',
)

HandlerType = Union[Callable, Type]


class Route:
    """A single URL route with pattern matching and handler dispatch.

    Args:
        path_pattern: URL pattern string (e.g. '/users/{id:d}').
        handler: A function or class that handles requests.
        methods: Allowed HTTP methods. Defaults to all methods.
            Ignored for class-based handlers (the class defines its own).
    """

    def __init__(
        self,
        path_pattern: str,
        handler: HandlerType,
        methods: Optional[List[str]] = None,
    ) -> None:
        if methods is None:
            methods = list(ALL_HTTP_METHODS)

        self._path_pattern = path_pattern
        self._handler = handler
        self._methods = [method.upper() for method in methods]

    def match(self, request_path: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Check if a request path matches this route's pattern.

        Returns:
            A tuple of (matched: bool, kwargs: dict or None).
        """
        result = parse(self._path_pattern, request_path)
        if result is not None:
            return True, result.named

        return False, None

    def resolve_handler(self, request: Any) -> Callable:
        """Resolve the callable handler for a given request.

        For class-based handlers, instantiates the class and looks up
        the method matching the HTTP verb. For function handlers, checks
        that the HTTP method is allowed.

        Args:
            request: The incoming request (must have a .method attribute).

        Returns:
            The callable handler function.

        Raises:
            HTTPError: If the HTTP method is not allowed.
        """
        if inspect.isclass(self._handler):
            handler = getattr(self._handler(), request.method.lower(), None)
            if handler is None:
                raise HTTPError(status=HTTPStatus.METHOD_NOT_ALLOWED)
        else:
            if request.method.upper() not in self._methods:
                raise HTTPError(status=HTTPStatus.METHOD_NOT_ALLOWED)
            handler = self._handler

        return handler

    def handle_request(self, request: Any, response: Any, **kwargs: Any) -> None:
        """Resolve and call the handler synchronously (WSGI path)."""
        handler = self.resolve_handler(request)
        handler(request, response, **kwargs)
