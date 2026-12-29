"""Session-based admin authentication helpers."""
from __future__ import annotations

import logging
import secrets
import time
from typing import Optional

import bcrypt
from fastapi import HTTPException, Request, status
from fastapi.responses import RedirectResponse

from app.config import get_settings

logger = logging.getLogger(__name__)

SESSION_USER_KEY = "admin_user"
SESSION_LOGIN_AT_KEY = "admin_login_at"


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Constant-time bcrypt verification. Returns False on any error."""
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode(
        "utf-8"
    )


def authenticate_admin(username: str, password: str) -> bool:
    """Validate admin credentials against environment-provided values."""
    settings = get_settings()

    expected_user = settings.ADMIN_USERNAME or ""
    expected_hash = settings.ADMIN_PASSWORD_HASH or ""

    # Constant-time username compare to avoid leaking which field was wrong.
    user_ok = secrets.compare_digest(username or "", expected_user)
    pass_ok = verify_password(password or "", expected_hash)

    # Always perform the password hash check even if username is wrong, to
    # equalize timing and avoid leaking valid usernames via response time.
    if not expected_hash:
        # No hash configured: never authenticate, but pretend to take time.
        time.sleep(0.25)
        return False

    if user_ok and pass_ok:
        return True

    # Slow down brute force attempts.
    time.sleep(0.5)
    return False


def is_session_valid(request: Request) -> bool:
    settings = get_settings()
    user = request.session.get(SESSION_USER_KEY)
    login_at = request.session.get(SESSION_LOGIN_AT_KEY)
    if not user or not isinstance(login_at, (int, float)):
        return False
    max_age = settings.ADMIN_SESSION_MINUTES * 60
    if time.time() - float(login_at) > max_age:
        return False
    return True


def get_current_admin(request: Request) -> str:
    """FastAPI dependency: returns admin username or raises 401."""
    if not is_session_valid(request):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
        )
    return request.session.get(SESSION_USER_KEY, "")


def require_admin_or_redirect(request: Request) -> Optional[RedirectResponse]:
    """Helper for HTML routes: returns a redirect if not authenticated."""
    if not is_session_valid(request):
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)
    return None


def login_session(request: Request, username: str) -> None:
    request.session[SESSION_USER_KEY] = username
    request.session[SESSION_LOGIN_AT_KEY] = time.time()


def logout_session(request: Request) -> None:
    request.session.pop(SESSION_USER_KEY, None)
    request.session.pop(SESSION_LOGIN_AT_KEY, None)
