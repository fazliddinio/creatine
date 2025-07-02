"""Built-in logging middleware for the Creatine framework.

Provides request/response logging with timing information
using Python's standard logging module.

Usage:
    from creatine.log import LoggingMiddleware

    app = Creatine()
    app.add_middleware(LoggingMiddleware)
"""

import logging
import time
from typing import Any

from .middleware import Middleware

logger = logging.getLogger("creatine.access")


class LoggingMiddleware(Middleware):
    """Logs each request with method, path, status code, and duration.

    Attach to an app to get automatic access logging:

        app.add_middleware(LoggingMiddleware)

    Log output example:
        GET /api/users -> 200 (3.2ms)

    Args:
        app: The wrapped application.
        level: Logging level (default: logging.INFO).
    """

    def __init__(self, app: Any, level: int = logging.INFO) -> None:
        super().__init__(app)
        self.level = level
        self._request_start: float = 0.0

    def process_request(self, req: Any) -> None:
        """Record the start time when a request arrives."""
        self._request_start = time.time()

    def process_response(self, req: Any, resp: Any) -> None:
        """Log the completed request with timing."""
        duration_ms = (time.time() - self._request_start) * 1000
        logger.log(
            self.level,
            "%s %s -> %s (%.1fms)",
            req.method,
            req.path,
            resp.status_code,
            duration_ms,
        )
