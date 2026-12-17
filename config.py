import os

from dotenv import load_dotenv

load_dotenv()


def database_url(url):
    """Neon and most hosts hand out postgres:// or postgresql://; SQLAlchemy needs the psycopg (v3) driver."""
    if url and url.startswith(("postgres://", "postgresql://")):
        return "postgresql+psycopg://" + url.split("://", 1)[1]
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = database_url(os.environ.get("DATABASE_URL"))
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SAMESITE = "Lax"
    # Vercel sets VERCEL=1 and serves over HTTPS only, so cookies can be marked Secure there.
    SESSION_COOKIE_SECURE = REMEMBER_COOKIE_SECURE = bool(os.environ.get("VERCEL"))
    POSTS_PER_PAGE = 12


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-only"
    # CI points this at a PostgreSQL service container; locally the tests fall back to in-memory SQLite.
    SQLALCHEMY_DATABASE_URI = database_url(os.environ.get("TEST_DATABASE_URL")) or "sqlite://"
    WTF_CSRF_ENABLED = False
