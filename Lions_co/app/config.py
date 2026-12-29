from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="Gift Order App", alias="APP_NAME")
    app_env: Literal["development", "production", "test"] = Field(
        default="development", alias="APP_ENV"
    )
    app_secret_key: str = Field(
        default="change-me-to-a-long-random-secret-minimum-32-characters",
        alias="APP_SECRET_KEY",
    )
    base_url: str = Field(default="http://localhost:8002", alias="BASE_URL")
    port: int = Field(default=8002, alias="PORT")

    org_name: str = Field(default="My Organization", alias="ORG_NAME")
    logo_url: str = Field(default="/static/logo.png", alias="LOGO_URL")
    gift_options_csv: str = Field(
        default="Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift",
        alias="GIFT_OPTIONS",
    )

    database_url: str = Field(default="sqlite:///./gift_orders.db", alias="DATABASE_URL")

    admin_username: str = Field(default="admin", alias="ADMIN_USERNAME")
    admin_password_hash: str = Field(default="", alias="ADMIN_PASSWORD_HASH")
    admin_session_minutes: int = Field(default=60, alias="ADMIN_SESSION_MINUTES")

    organizer_email: str = Field(default="organizer@example.com", alias="ORGANIZER_EMAIL")
    email_provider: str = Field(default="smtp", alias="EMAIL_PROVIDER")
    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    smtp_from_address: str = Field(default="", alias="SMTP_FROM_ADDRESS")
    smtp_use_tls: bool = Field(default=True, alias="SMTP_USE_TLS")

    cookie_secure: bool = Field(default=False, alias="COOKIE_SECURE")
    rate_limit_order: str = Field(default="5/minute", alias="RATE_LIMIT_ORDER")
    rate_limit_admin: str = Field(default="5/minute", alias="RATE_LIMIT_ADMIN")
    enable_hsts: bool = Field(default=False, alias="ENABLE_HSTS")

    azure_key_vault_url: str = Field(default="", alias="AZURE_KEY_VAULT_URL")

    @field_validator("app_secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("APP_SECRET_KEY must be at least 32 characters long.")
        return value

    @field_validator("admin_session_minutes")
    @classmethod
    def validate_admin_session_minutes(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("ADMIN_SESSION_MINUTES must be greater than zero.")
        return value

    @property
    def gift_options(self) -> list[str]:
        return [item.strip() for item in self.gift_options_csv.split(",") if item.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def smtp_configured(self) -> bool:
        return bool(
            self.smtp_host
            and self.smtp_from_address
            and self.organizer_email
            and self.email_provider.lower() == "smtp"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
