"""Utility functions for the Creatine framework.

Contains helpers for static file handling, WSGI fallback apps,
and testing utilities.
"""

from typing import Callable, List, Tuple


# --- Static file helpers ---

def request_for_static(request_path: str, static_root: str) -> bool:
    """Check if a request path targets a static file."""
    return request_path.startswith(static_root)


def cut_static_root(static_file_path: str, static_root: str) -> str:
    """Strip the static root prefix from a file path.

    Args:
        static_file_path: Full request path (e.g. '/static/css/main.css').
        static_root: The static root prefix (e.g. '/static').

    Returns:
        The path without the prefix (e.g. '/css/main.css').
    """
    assert static_file_path.startswith(static_root)
    return static_file_path[len(static_root):]


# --- WSGI helpers ---

def empty_wsgi_app() -> Callable:
    """Return a minimal WSGI app that always responds with 404.

    Used as a fallback for WhiteNoise when no static file matches.
    """
    def wsgi(environ: dict, start_response: Callable) -> List[bytes]:
        status = '404 Not Found'
        body = b'Not Found'
        headers: List[Tuple[str, str]] = [('Content-Type', 'text/plain')]
        start_response(status, headers)
        return [body]

    return wsgi


# --- Test helpers ---

def url(path: str, base: str = "http://testserver") -> str:
    """Build a full test URL from a relative path.

    Args:
        path: Relative path (e.g. '/home').
        base: Base URL for the test server.

    Returns:
        Full URL string (e.g. 'http://testserver/home').
    """
    return f"{base}{path}"
