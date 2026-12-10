import pytest

from app import create_app
from app.extensions import db
from app.services import auth as auth_service
from app.services import posts as post_service
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(name):
    return auth_service.register(name, f"{name}@example.com", "password123")


def make_post(user, **overrides):
    data = dict(kind="offer", title="Spanish conversation", description="Relaxed practice with a native speaker.",
                category="Languages", level="beginner", mode="online", location="", availability="Evenings")
    data.update(overrides)
    return post_service.create(user, data)


def login(client, name):
    return client.post("/login", data={"email": f"{name}@example.com", "password": "password123"},
                       follow_redirects=True)
