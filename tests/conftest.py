import pytest

import creatine


@pytest.fixture
def app():
    return creatine.Creatine(templates_dir="tests/templates")


@pytest.fixture
def client(app):
    return app.session()
