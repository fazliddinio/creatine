"""Tests for the built-in LoggingMiddleware."""

import logging

from creatine.log import LoggingMiddleware
from creatine.utils import url


def test_logging_middleware_logs_requests(app, client, caplog):
    app.add_middleware(LoggingMiddleware)

    @app.route("/logged")
    def logged(req, resp):
        resp.text = "logged"

    with caplog.at_level(logging.INFO, logger="creatine.access"):
        client.get(url("/logged"))

    assert "GET /logged" in caplog.text
    assert "200" in caplog.text
    assert "ms" in caplog.text
