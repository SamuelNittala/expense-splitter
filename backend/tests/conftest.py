import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db as _db


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return _db


@pytest.fixture
def auth_headers(client):
    """Register a user and return auth headers."""
    def _auth_headers(email="alice@example.com", name="Alice"):
        client.post("/api/auth/register", json={
            "email": email,
            "password": "password123",
            "name": name,
        })
        resp = client.post("/api/auth/login", json={
            "email": email,
            "password": "password123",
        })
        token = resp.get_json()["token"]
        return {"Authorization": f"Bearer {token}"}
    return _auth_headers
