"""FastAPI application entrypoint."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.sessions import SessionMiddleware

from app.config import get_settings
from app.csrf import get_or_create_csrf_token
from app.rate_limiter import limiter
from app.routers import admin as admin_router
from app.routers import public as public_router
from app.security_headers import SecurityHeadersMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        # Hide auto docs in production - they aren't useful for end users
        # and can leak route shapes to attackers.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    # Middleware order matters: session must be available before CSRF/auth code,
    # security headers wrap everything.
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.APP_SECRET_KEY,
        https_only=settings.COOKIE_SECURE,
        same_site="lax",
        max_age=settings.ADMIN_SESSION_MINUTES * 60,
        session_cookie="gift_session",
    )

    # Rate limiting wiring
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Static files & templates
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    templates = Jinja2Templates(directory="app/templates")
    templates.env.autoescape = True

    templates.env.globals["ORG_NAME"] = settings.ORG_NAME
    templates.env.globals["LOGO_URL"] = settings.LOGO_URL
    templates.env.globals["APP_NAME"] = settings.APP_NAME

    # Provide the templates object to routers via dependency injection on app.state
    app.state.templates = templates

    # Routers
    app.include_router(public_router.router)
    app.include_router(admin_router.router)

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> PlainTextResponse:
        return PlainTextResponse("ok")

    @app.middleware("http")
    async def ensure_csrf_token(request: Request, call_next):
        # Ensure a CSRF token exists for any authenticated/form session
        # so templates can render it without an extra round trip.
        if request.url.path.startswith("/static"):
            return await call_next(request)
        try:
            get_or_create_csrf_token(request)
        except Exception:  # noqa: BLE001
            # Session middleware may not be initialised for some edge paths.
            pass
        return await call_next(request)

    @app.exception_handler(404)
    async def not_found(_: Request, __):  # type: ignore[no-untyped-def]
        return JSONResponse(status_code=404, content={"detail": "Not found"})

    @app.exception_handler(500)
    async def server_error(_: Request, exc: Exception):  # type: ignore[no-untyped-def]
        logger.exception("Unhandled server error: %s", exc.__class__.__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return app


app = create_app()
