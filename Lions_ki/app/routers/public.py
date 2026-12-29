"""Public-facing routes: gift order form + confirmation page."""
from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.csrf import get_or_create_csrf_token, rotate_csrf_token, validate_csrf_token
from app.database import get_db
from app.email_service import send_order_notification
from app.models import Order
from app.rate_limiter import limiter
from app.schemas import OrderCreate

logger = logging.getLogger(__name__)
router = APIRouter()


def _hash_ip(request: Request) -> str | None:
    client = request.client
    if not client or not client.host:
        return None
    settings = get_settings()
    salt = settings.APP_SECRET_KEY[:32]
    return hashlib.sha256((salt + client.host).encode("utf-8")).hexdigest()


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request) -> HTMLResponse:
    settings = get_settings()
    templates = request.app.state.templates
    return templates.TemplateResponse(
        "landing.html",
        {
            "request": request,
            "gift_options": settings.gift_options_list,
        },
    )


def _content_page(request: Request, template_name: str, **context: object) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(
        template_name,
        {"request": request, **context},
    )


@router.get("/how-it-works", response_class=HTMLResponse)
async def how_it_works(request: Request) -> HTMLResponse:
    return _content_page(request, "how_it_works.html")


@router.get("/why-our-program", response_class=HTMLResponse)
async def why_our_program(request: Request) -> HTMLResponse:
    return _content_page(request, "why_program.html")


@router.get("/available-gifts", response_class=HTMLResponse)
async def available_gifts(request: Request) -> HTMLResponse:
    settings = get_settings()
    return _content_page(
        request,
        "available_gifts.html",
        gift_options=settings.gift_options_list,
    )


@router.get("/faq", response_class=HTMLResponse)
async def faq(request: Request) -> HTMLResponse:
    return _content_page(request, "faq.html")


@router.get("/contact", response_class=HTMLResponse)
async def contact(request: Request) -> HTMLResponse:
    settings = get_settings()
    return _content_page(
        request,
        "contact.html",
        organizer_email=settings.ORGANIZER_EMAIL,
    )


@router.get("/orders", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    settings = get_settings()
    templates = request.app.state.templates
    csrf_token = get_or_create_csrf_token(request)
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "csrf_token": csrf_token,
            "gift_options": settings.gift_options_list,
            "errors": [],
            "form_data": {},
        },
    )


@router.post("/orders")
@limiter.limit(lambda: get_settings().RATE_LIMIT_ORDER)
async def submit_order(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str | None = Form(default=None),
    gift_choice: str = Form(...),
    quantity: int = Form(default=1),
    shipping_address: str = Form(...),
    notes: str | None = Form(default=None),
    consent_given: str | None = Form(default=None),
    website: str | None = Form(default=None),  # honeypot
    csrf_token: str = Form(default=""),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    templates = request.app.state.templates

    # CSRF
    validate_csrf_token(request, csrf_token)

    # Honeypot: silently accept-but-discard. Returning a generic confirmation
    # avoids signalling to bots that we detected them.
    if website:
        logger.info("Honeypot triggered; submission discarded.")
        return RedirectResponse(url="/confirmation?id=0", status_code=status.HTTP_303_SEE_OTHER)

    form_data = {
        "full_name": full_name,
        "email": email,
        "phone": phone or "",
        "gift_choice": gift_choice,
        "quantity": quantity,
        "shipping_address": shipping_address,
        "notes": notes or "",
    }

    errors: list[str] = []
    consent_bool = (consent_given or "").lower() in {"on", "true", "1", "yes"}

    try:
        payload = OrderCreate(
            full_name=full_name,
            email=email,
            phone=phone or None,
            gift_choice=gift_choice,
            quantity=quantity,
            shipping_address=shipping_address,
            notes=notes or None,
            consent_given=consent_bool,
        )
        payload.validate_gift_choice(settings.gift_options_list)
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            for e in exc.errors():
                loc = ".".join(str(x) for x in e.get("loc", ()))
                errors.append(f"{loc}: {e.get('msg', 'invalid value')}")
        else:
            errors.append(str(exc))
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "csrf_token": get_or_create_csrf_token(request),
                "gift_options": settings.gift_options_list,
                "errors": errors,
                "form_data": form_data,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = datetime.now(UTC)
    order = Order(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        gift_choice=payload.gift_choice,
        quantity=payload.quantity,
        shipping_address=payload.shipping_address,
        notes=payload.notes,
        consent_given=payload.consent_given,
        status="new",
        email_notification_status="pending",
        created_at=now,
        updated_at=now,
        ip_hash=_hash_ip(request),
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    logger.info(
        "Order created order_id=%s gift=%s quantity=%s",
        order.id,
        order.gift_choice,
        order.quantity,
    )

    # Try to email; never let SMTP failure surface to the user.
    notification_status = send_order_notification(order)
    order.email_notification_status = notification_status
    db.commit()

    # Rotate CSRF token after successful state change.
    rotate_csrf_token(request)

    return RedirectResponse(
        url=f"/confirmation?id={order.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/confirmation", response_class=HTMLResponse)
async def confirmation(
    request: Request,
    id: int = 0,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    templates = request.app.state.templates
    safe_summary = None
    if id and id > 0:
        order = db.get(Order, id)
        if order is not None:
            safe_summary = {
                "id": order.id,
                "gift_choice": order.gift_choice,
                "quantity": order.quantity,
                "created_at": order.created_at.isoformat(),
            }
    return templates.TemplateResponse(
        "confirmation.html",
        {"request": request, "order": safe_summary},
    )
