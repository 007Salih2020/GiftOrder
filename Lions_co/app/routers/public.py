from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.csrf import generate_csrf_token, rotate_csrf_token, validate_csrf_token
from app.database import get_db
from app.email_service import send_new_order_notification
from app.models import Order
from app.rate_limiter import limiter
from app.schemas import OrderCreate


router = APIRouter()
logger = logging.getLogger("gift_order.public")
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


def collect_form_errors(exc: ValidationError) -> dict[str, str]:
    errors: dict[str, str] = {}
    for error in exc.errors():
        location = error.get("loc", [])
        field_name = str(location[-1]) if location else "form"
        if field_name not in errors:
            errors[field_name] = error.get("msg", "Invalid value.")
    return errors


def hash_ip_address(ip_address: str | None, secret_key: str) -> str | None:
    if not ip_address:
        return None
    return hashlib.sha256(f"{secret_key}:{ip_address}".encode("utf-8")).hexdigest()


def render_form(
    request: Request,
    *,
    form_data: dict[str, Any] | None = None,
    errors: dict[str, str] | None = None,
    status_code: int = status.HTTP_200_OK,
):
    settings = get_settings()
    context = {
        "request": request,
        "title": settings.app_name,
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "gift_options": settings.gift_options,
        "form_data": form_data or {},
        "errors": errors or {},
        "csrf_token": rotate_csrf_token(request),
    }
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=context,
        status_code=status_code,
    )


def render_generic_confirmation(request: Request):
    settings = get_settings()
    context = {
        "request": request,
        "title": "Order Received",
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "order_reference": "received",
        "gift_choice": "Order received",
        "quantity": "N/A",
        "created_at": None,
        "generic_response": True,
    }
    return templates.TemplateResponse(
        request=request,
        name="confirmation.html",
        context=context,
        status_code=status.HTTP_200_OK,
    )


@router.get("/", name="homepage")
async def homepage(request: Request):
    settings = get_settings()
    context = {
        "request": request,
        "title": settings.app_name,
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "gift_options": settings.gift_options,
        "form_data": {},
        "errors": {},
        "csrf_token": generate_csrf_token(request),
    }
    return templates.TemplateResponse(request=request, name="index.html", context=context)


@router.post("/order", name="submit_order")
@limiter.limit(get_settings().rate_limit_order)
async def submit_order(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    form = await request.form()

    if not validate_csrf_token(request, form.get("csrf_token")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request.")

    honeypot_value = str(form.get("honeypot", "")).strip()
    if honeypot_value:
        logger.info(
            "Blocked suspected bot submission.",
            extra={"event": "honeypot_blocked", "path": str(request.url.path)},
        )
        return render_generic_confirmation(request)

    raw_form = {
        "full_name": str(form.get("full_name", "")).strip(),
        "email": str(form.get("email", "")).strip(),
        "phone": str(form.get("phone", "")).strip(),
        "gift_choice": str(form.get("gift_choice", "")).strip(),
        "quantity": str(form.get("quantity", "1")).strip(),
        "shipping_address": str(form.get("shipping_address", "")).strip(),
        "notes": str(form.get("notes", "")).strip(),
        "consent_given": form.get("consent_given") in {"on", "true", "1", "yes"},
    }

    try:
        order_in = OrderCreate.model_validate(raw_form, context={"gift_options": settings.gift_options})
    except ValidationError as exc:
        return render_form(
            request,
            form_data=raw_form,
            errors=collect_form_errors(exc),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    order = Order(
        full_name=order_in.full_name,
        email=str(order_in.email),
        phone=order_in.phone,
        gift_choice=order_in.gift_choice,
        quantity=order_in.quantity,
        shipping_address=order_in.shipping_address,
        notes=order_in.notes,
        consent_given=order_in.consent_given,
        status="new",
        email_notification_status="pending",
        ip_hash=hash_ip_address(request.client.host if request.client else None, settings.app_secret_key),
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    notification_status = send_new_order_notification(order, settings)
    order.email_notification_status = notification_status
    db.add(order)
    db.commit()

    logger.info(
        "Gift order created.",
        extra={
            "event": "order_created",
            "order_id": order.id,
            "gift_choice": order.gift_choice,
            "quantity": order.quantity,
            "status": order.status,
            "email_notification_status": order.email_notification_status,
        },
    )

    return RedirectResponse(
        url=request.url_for("confirmation_page", order_id=order.id),
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/confirmation/{order_id}", name="confirmation_page")
async def confirmation_page(request: Request, order_id: int, db: Session = Depends(get_db)):
    settings = get_settings()
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    context = {
        "request": request,
        "title": "Order Confirmation",
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "order_reference": order.id,
        "gift_choice": order.gift_choice,
        "quantity": order.quantity,
        "created_at": order.created_at,
        "generic_response": False,
    }
    return templates.TemplateResponse(
        request=request,
        name="confirmation.html",
        context=context,
    )


@router.get("/healthz", name="healthcheck", include_in_schema=False)
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
