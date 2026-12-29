from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationInfo, field_validator


PHONE_PATTERN = re.compile(r"^[0-9+\-\s()]{0,30}$")
ORDER_STATUSES = ("new", "pending", "fulfilled", "cancelled")


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    gift_choice: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=10)
    shipping_address: str = Field(min_length=10, max_length=500)
    notes: str | None = Field(default=None, max_length=300)
    consent_given: bool

    @field_validator("email")
    @classmethod
    def validate_email_length(cls, value: EmailStr) -> EmailStr:
        if len(str(value)) > 254:
            raise ValueError("Email must be 254 characters or fewer.")
        return value

    @field_validator("phone", "notes", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not PHONE_PATTERN.fullmatch(value):
            raise ValueError(
                "Phone may only contain digits, spaces, parentheses, plus signs, or hyphens."
            )
        return value

    @field_validator("gift_choice")
    @classmethod
    def validate_gift_choice(cls, value: str, info: ValidationInfo) -> str:
        gift_options = info.context.get("gift_options", []) if info.context else []
        if gift_options and value not in gift_options:
            raise ValueError("Select a valid gift option.")
        return value

    @field_validator("consent_given")
    @classmethod
    def validate_consent(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("Consent is required.")
        return value


class AdminLogin(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=255)


class OrderStatusUpdate(BaseModel):
    status: Literal["new", "pending", "fulfilled", "cancelled"]
