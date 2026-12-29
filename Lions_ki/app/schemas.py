"""Pydantic v2 schemas for input validation."""
from __future__ import annotations

import re
from typing import List

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# Permissive but bounded phone pattern: digits, spaces, + - ( ).
_PHONE_RE = re.compile(r"^[0-9+\-()\s]{0,30}$")


class OrderCreate(BaseModel):
    """Validated payload for creating a new gift order."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    gift_choice: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=10, default=1)
    shipping_address: str = Field(min_length=10, max_length=500)
    notes: str | None = Field(default=None, max_length=300)
    consent_given: bool

    @field_validator("email")
    @classmethod
    def _email_max_len(cls, v: str) -> str:
        if len(v) > 254:
            raise ValueError("Email is too long.")
        return v

    @field_validator("phone")
    @classmethod
    def _phone_format(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        if not _PHONE_RE.fullmatch(v):
            raise ValueError("Phone contains invalid characters.")
        return v

    @field_validator("consent_given")
    @classmethod
    def _consent_required(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Consent is required to submit an order.")
        return v

    def validate_gift_choice(self, allowed: List[str]) -> None:
        if self.gift_choice not in allowed:
            raise ValueError("Invalid gift choice.")


class OrderStatusUpdate(BaseModel):
    """Admin payload for updating an order's status."""

    status: str = Field(min_length=1, max_length=20)
