"""Route matching and request dispatch."""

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
    """A single URL route with pattern matching and handler dispatch."""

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
        result = parse(self._path_pattern, request_path)
        if result is not None:
            return True, result.named
        return False, None

    def resolve_handler(self, request: Any) -> Callable:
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
        handler = self.resolve_handler(request)
        handler(request, response, **kwargs)
