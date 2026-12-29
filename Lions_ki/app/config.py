"""Application configuration loaded from environment variables / .env."""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are loaded from a local ``.env`` file in development and from
    Azure App Service Application Settings / Key Vault in production.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Gift Order App"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = Field(default="dev-insecure-key-change-me-please-1234567890")
    BASE_URL: str = "http://localhost:8000"

    # Organization
    ORG_NAME: str = "My Organization"
    LOGO_URL: str = "/static/logo.png"
    GIFT_OPTIONS: str = "Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift"

    # Database
    DATABASE_URL: str = "sqlite:///./gift_orders.db"

    # Admin
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD_HASH: str = ""
    ADMIN_SESSION_MINUTES: int = 60

    # Email
    ORGANIZER_EMAIL: str = "organizer@example.com"
    EMAIL_PROVIDER: str = "smtp"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_ADDRESS: str = "no-reply@example.com"
    SMTP_USE_TLS: bool = True

    # Security
    COOKIE_SECURE: bool = False
    RATE_LIMIT_ORDER: str = "5/minute"
    RATE_LIMIT_ADMIN: str = "5/minute"
    ENABLE_HSTS: bool = False

    # Azure
    AZURE_KEY_VAULT_URL: str = ""

    @field_validator("APP_SECRET_KEY")
    @classmethod
    def _validate_secret(cls, v: str) -> str:
        if not v or len(v) < 32:
            # Soft-warn in dev: still allow a default but make it obvious.
            # Production deployments should always supply a strong key.
            return v.ljust(32, "x")
        return v

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() in {"prod", "production"}

    @property
    def gift_options_list(self) -> List[str]:
        return [g.strip() for g in self.GIFT_OPTIONS.split(",") if g.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance (single source of truth)."""
    return Settings()
