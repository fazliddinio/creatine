"""Utility helpers for the Creatine framework."""

from typing import Callable, List, Tuple


def request_for_static(request_path: str, static_root: str) -> bool:
    """Check if a request path targets a static file."""
    return request_path.startswith(static_root)


def cut_static_root(static_file_path: str, static_root: str) -> str:
    """Strip the static root prefix from a file path."""
    assert static_file_path.startswith(static_root)
    return static_file_path[len(static_root):]


def empty_wsgi_app() -> Callable:
    """Return a minimal WSGI app that always returns 404."""
    def wsgi(environ: dict, start_response: Callable) -> List[bytes]:
        status = '404 Not Found'
        body = b'Not Found'
        headers: List[Tuple[str, str]] = [('Content-Type', 'text/plain')]
        start_response(status, headers)
        return [body]
    return wsgi


def url(path: str, base: str = "http://testserver") -> str:
    """Build a full test URL from a relative path."""
    return f"{base}{path}"
