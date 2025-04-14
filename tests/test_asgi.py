"""Tests for the ASGI adapter and async handler support."""

import asyncio

import pytest

from creatine import Creatine
from creatine.asgi import ASGIAdapter, ASGIRequest


@pytest.fixture
def asgi_app():
    app = Creatine(templates_dir="tests/templates")
    return app


class FakeReceive:
    """Mock ASGI receive callable that returns an empty body."""

    def __init__(self, body: bytes = b""):
        self.body = body
        self.called = False

    async def __call__(self):
        if not self.called:
            self.called = True
            return {"type": "http.request", "body": self.body, "more_body": False}
        return {"type": "http.disconnect"}


class FakeSend:
    """Mock ASGI send callable that records messages."""

    def __init__(self):
        self.messages = []

    async def __call__(self, message):
        self.messages.append(message)

    @property
    def status(self):
        for msg in self.messages:
            if msg["type"] == "http.response.start":
                return msg["status"]
        return None

    @property
    def body(self):
        for msg in self.messages:
            if msg["type"] == "http.response.body":
                return msg["body"]
        return b""


def test_asgi_request_properties():
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/users/42",
        "query_string": b"sort=name",
        "scheme": "https",
        "headers": [(b"host", b"example.com")],
    }
    req = ASGIRequest(scope, body=b'{"name": "test"}')

    assert req.method == "POST"
    assert req.path == "/users/42"
    assert req.query_string == "sort=name"
    assert req.url == "https://example.com/users/42"
    assert req.body == b'{"name": "test"}'


def test_asgi_sync_handler(asgi_app):
    @asgi_app.route("/hello")
    def hello(req, resp):
        resp.text = "Hello ASGI"

    adapter = asgi_app.as_asgi()

    scope = {"type": "http", "method": "GET", "path": "/hello", "headers": []}
    receive = FakeReceive()
    send = FakeSend()

    asyncio.run(adapter(scope, receive, send))

    assert send.status == 200
    assert send.body == b"Hello ASGI"


def test_asgi_async_handler(asgi_app):
    @asgi_app.route("/async")
    async def async_hello(req, resp):
        resp.json = {"async": True}

    adapter = asgi_app.as_asgi()

    scope = {"type": "http", "method": "GET", "path": "/async", "headers": []}
    receive = FakeReceive()
    send = FakeSend()

    asyncio.run(adapter(scope, receive, send))

    assert send.status == 200
    assert b'"async": true' in send.body


def test_asgi_404(asgi_app):
    def on_exception(req, resp, exc):
        resp.text = str(exc)
        resp.status_code = getattr(exc, 'status', 500)

    asgi_app.add_exception_handler(on_exception)

    adapter = asgi_app.as_asgi()

    scope = {"type": "http", "method": "GET", "path": "/nope", "headers": []}
    receive = FakeReceive()
    send = FakeSend()

    asyncio.run(adapter(scope, receive, send))

    assert send.status == 404
