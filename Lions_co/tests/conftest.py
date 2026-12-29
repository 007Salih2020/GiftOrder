from __future__ import annotations

import re
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient


TEST_ADMIN_USERNAME = "admin"
TEST_ADMIN_PASSWORD = "LocalAdmin123!"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    database_path = tmp_path / "test_gift_orders.db"
    admin_password_hash = bcrypt.hashpw(
        TEST_ADMIN_PASSWORD.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    monkeypatch.setenv("APP_NAME", "Gift Order Test App")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_SECRET_KEY", "test-secret-key-with-32-characters-minimum")
    monkeypatch.setenv("BASE_URL", "http://testserver")
    monkeypatch.setenv("ORG_NAME", "Test Lions")
    monkeypatch.setenv("LOGO_URL", "/static/logo.png")
    monkeypatch.setenv(
        "GIFT_OPTIONS",
        "Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift",
    )
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    monkeypatch.setenv("ADMIN_USERNAME", TEST_ADMIN_USERNAME)
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", admin_password_hash)
    monkeypatch.setenv("ADMIN_SESSION_MINUTES", "60")
    monkeypatch.setenv("ORGANIZER_EMAIL", "organizer@example.com")
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "")
    monkeypatch.setenv("SMTP_PASSWORD", "")
    monkeypatch.setenv("SMTP_FROM_ADDRESS", "")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("RATE_LIMIT_ORDER", "100/minute")
    monkeypatch.setenv("RATE_LIMIT_ADMIN", "100/minute")
    monkeypatch.setenv("ENABLE_HSTS", "false")

    from app.config import get_settings
    from app.database import Base, get_engine, reset_database_state

    get_settings.cache_clear()
    reset_database_state()

    from app.main import create_app

    app = create_app()
    engine = get_engine()
    Base.metadata.create_all(bind=engine)

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    reset_database_state()
    get_settings.cache_clear()


@pytest.fixture()
def admin_credentials() -> tuple[str, str]:
    return TEST_ADMIN_USERNAME, TEST_ADMIN_PASSWORD


@pytest.fixture()
def db_session():
    from app.database import get_session_factory

    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def extract_csrf_token():
    pattern = re.compile(r'name="csrf_token" value="([^"]+)"')

    def _extract(html: str) -> str:
        match = pattern.search(html)
        assert match, "CSRF token not found in HTML response."
        return match.group(1)

    return _extract
