"""Lightweight CSRF protection: per-session double-submit token.

A token is generated on first GET, stored in the session, and must be echoed
back from the form on POST. Tokens are compared in constant time.
"""
from __future__ import annotations

import secrets

from fastapi import HTTPException, Request, status

CSRF_SESSION_KEY = "csrf_token"
CSRF_FORM_FIELD = "csrf_token"


def get_or_create_csrf_token(request: Request) -> str:
    token = request.session.get(CSRF_SESSION_KEY)
    if not token or not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        request.session[CSRF_SESSION_KEY] = token
    return token


def rotate_csrf_token(request: Request) -> str:
    token = secrets.token_urlsafe(32)
    request.session[CSRF_SESSION_KEY] = token
    return token


def validate_csrf_token(request: Request, submitted_token: str | None) -> None:
    expected = request.session.get(CSRF_SESSION_KEY)
    if (
        not expected
        or not submitted_token
        or not isinstance(expected, str)
        or not secrets.compare_digest(expected, submitted_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSRF token"
        )
