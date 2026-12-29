from __future__ import annotations

import time

import bcrypt
from fastapi import HTTPException, Request, status

from app.config import Settings, get_settings


SESSION_AUTH_KEY = "is_admin"
SESSION_LOGIN_TS_KEY = "admin_logged_in_at"
SESSION_USERNAME_KEY = "admin_username"


def verify_admin_credentials(username: str, password: str, settings: Settings) -> bool:
    try:
        password_matches = bcrypt.checkpw(
            password.encode("utf-8"),
            settings.admin_password_hash.encode("utf-8"),
        )
    except ValueError:
        return False

    return username == settings.admin_username and password_matches


def login_admin(request: Request, settings: Settings) -> None:
    request.session.clear()
    request.session[SESSION_AUTH_KEY] = True
    request.session[SESSION_LOGIN_TS_KEY] = time.time()
    request.session[SESSION_USERNAME_KEY] = settings.admin_username


def logout_admin(request: Request) -> None:
    request.session.clear()


def is_admin_authenticated(request: Request, settings: Settings | None = None) -> bool:
    active_settings = settings or get_settings()
    if request.session.get(SESSION_AUTH_KEY) is not True:
        return False

    logged_in_at = request.session.get(SESSION_LOGIN_TS_KEY)
    if not isinstance(logged_in_at, (int, float)):
        request.session.clear()
        return False

    session_age_seconds = time.time() - float(logged_in_at)
    if session_age_seconds > active_settings.admin_session_minutes * 60:
        request.session.clear()
        return False

    return True


def require_admin(request: Request) -> None:
    settings = get_settings()
    if not is_admin_authenticated(request, settings):
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            detail="Authentication required.",
            headers={"Location": "/admin/login"},
        )
