from __future__ import annotations

import hmac
import secrets

from fastapi import Request


CSRF_SESSION_KEY = "csrf_token"


def generate_csrf_token(request: Request) -> str:
    token = request.session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        request.session[CSRF_SESSION_KEY] = token
    return token


def rotate_csrf_token(request: Request) -> str:
    token = secrets.token_urlsafe(32)
    request.session[CSRF_SESSION_KEY] = token
    return token


def validate_csrf_token(request: Request, submitted_token: str | None) -> bool:
    stored_token = request.session.get(CSRF_SESSION_KEY)
    if not stored_token or not submitted_token:
        return False
    return hmac.compare_digest(str(stored_token), str(submitted_token))
