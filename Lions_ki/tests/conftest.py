"""Shared pytest fixtures: ephemeral SQLite DB + TestClient."""
from __future__ import annotations

import os
import tempfile

import bcrypt
import pytest

# Configure environment BEFORE app modules are imported.
TEST_ADMIN_USER = "admin"
TEST_ADMIN_PASSWORD = "TestPass!23456"
TEST_ADMIN_HASH = bcrypt.hashpw(
    TEST_ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt(rounds=4)
).decode("utf-8")

_TMP_DB = tempfile.NamedTemporaryFile(prefix="gift_test_", suffix=".db", delete=False)
_TMP_DB.close()

os.environ.setdefault("APP_ENV", "test")
os.environ["APP_SECRET_KEY"] = "test-secret-key-which-is-definitely-long-enough-xx"
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"
os.environ["ADMIN_USERNAME"] = TEST_ADMIN_USER
os.environ["ADMIN_PASSWORD_HASH"] = TEST_ADMIN_HASH
os.environ["ADMIN_SESSION_MINUTES"] = "60"
os.environ["GIFT_OPTIONS"] = "Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift"
os.environ["RATE_LIMIT_ORDER"] = "1000/minute"
os.environ["RATE_LIMIT_ADMIN"] = "1000/minute"
os.environ["COOKIE_SECURE"] = "false"
os.environ["ENABLE_HSTS"] = "false"
os.environ["SMTP_HOST"] = ""  # disable email in tests by default
os.environ["ORGANIZER_EMAIL"] = "organizer@example.com"

# Reset cached settings then create tables on the test DB.
from app.config import get_settings  # noqa: E402

get_settings.cache_clear()  # type: ignore[attr-defined]

from app.database import Base, engine  # noqa: E402
from app import models  # noqa: F401,E402

Base.metadata.create_all(bind=engine)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def admin_credentials() -> tuple[str, str]:
    return TEST_ADMIN_USER, TEST_ADMIN_PASSWORD


def _extract_csrf(html: str) -> str:
    """Pull the csrf_token value out of a rendered form."""
    marker = 'name="csrf_token" value="'
    idx = html.find(marker)
    assert idx != -1, "csrf token not found in HTML"
    start = idx + len(marker)
    end = html.find('"', start)
    return html[start:end]


@pytest.fixture()
def extract_csrf():
    return _extract_csrf
