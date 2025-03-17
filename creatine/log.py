"""Built-in logging middleware for the Creatine framework."""

import logging
import time
from typing import Any

from .middleware import Middleware

logger = logging.getLogger("creatine.access")


class LoggingMiddleware(Middleware):
    """Logs each request with method, path, status, and duration."""

    def __init__(self, app: Any, level: int = logging.INFO) -> None:
        super().__init__(app)
        self.level = level
        self._request_start: float = 0.0

    def process_request(self, req: Any) -> None:
        self._request_start = time.time()

    def process_response(self, req: Any, resp: Any) -> None:
        duration_ms = (time.time() - self._request_start) * 1000
        logger.log(
            self.level,
            "%s %s -> %s (%.1fms)",
            req.method,
            req.path,
            resp.status_code,
            duration_ms,
        )
