import pytest

from creatine.exceptions import HTTPError
from creatine.utils import url


def test_function_handler_empty_methods(app, client):
    @app.route("/")
    def home(req, resp):
        resp.text = "Welcome Home."

    response = client.get(url("/"))
    assert response.status_code == 200


def test_function_handler_only_specified_methods(app, client):
    @app.route("/", methods=["get"])
    def home(req, resp):
        resp.text = "Welcome Home."

    get_response = client.get(url("/"))
    assert get_response.status_code == 200

    with pytest.raises(HTTPError):
        client.post(url("/"))


def test_class_handler_get(app, client):
    response_text = "this is a get request"

    @app.route("/book")
    class BookResource:
        def get(self, req, resp):
            resp.text = response_text

    assert client.get(url("/book")).text == response_text


def test_class_handler_post(app, client):
    response_text = "this is a post request"

    @app.route("/book")
    class BookResource:
        def post(self, req, resp):
            resp.text = response_text

    assert client.post(url("/book")).text == response_text


def test_class_handler_not_allowed_method(app, client):
    @app.route("/book")
    class BookResource:
        def post(self, req, resp):
            resp.text = "yolo"

    with pytest.raises(HTTPError):
        client.get(url("/book"))


def test_class_handler_ignores_route_methods(app, client):
    response_text = "this is a get request"

    @app.route("/book", methods=["post"])
    class BookResource:
        def get(self, req, resp):
            resp.text = response_text

    assert client.get(url("/book")).text == response_text
