from __future__ import annotations

import asyncio
import csv
import io
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import is_admin_authenticated, login_admin, logout_admin, require_admin, verify_admin_credentials
from app.config import get_settings
from app.csrf import generate_csrf_token, rotate_csrf_token, validate_csrf_token
from app.database import get_db
from app.models import Order
from app.rate_limiter import limiter
from app.schemas import AdminLogin, ORDER_STATUSES, OrderStatusUpdate


router = APIRouter(prefix="/admin", tags=["admin"])
logger = logging.getLogger("gift_order.admin")
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


def apply_admin_cache_headers(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"


@router.get("/login", name="admin_login")
async def admin_login_page(request: Request):
    settings = get_settings()
    if is_admin_authenticated(request, settings):
        return RedirectResponse(url=request.url_for("admin_orders"), status_code=status.HTTP_303_SEE_OTHER)

    context = {
        "request": request,
        "title": "Admin Login",
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "error_message": "",
        "username": "",
        "csrf_token": generate_csrf_token(request),
    }
    response = templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context=context,
    )
    apply_admin_cache_headers(response)
    return response


@router.post("/login", name="admin_login_submit")
@limiter.limit(get_settings().rate_limit_admin)
async def admin_login_submit(request: Request):
    settings = get_settings()
    form = await request.form()

    if not validate_csrf_token(request, form.get("csrf_token")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request.")

    payload = {
        "username": str(form.get("username", "")).strip(),
        "password": str(form.get("password", "")),
    }

    error_message = "Invalid credentials."
    try:
        login_form = AdminLogin.model_validate(payload)
    except ValidationError:
        await asyncio.sleep(1)
        context = {
            "request": request,
            "title": "Admin Login",
            "org_name": settings.org_name,
            "logo_url": settings.logo_url,
            "error_message": error_message,
            "username": payload["username"],
            "csrf_token": rotate_csrf_token(request),
        }
        response = templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context=context,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
        apply_admin_cache_headers(response)
        return response

    if not verify_admin_credentials(login_form.username, login_form.password, settings):
        await asyncio.sleep(1)
        logger.info(
            "Admin login failed.",
            extra={"event": "admin_login_failed"},
        )
        context = {
            "request": request,
            "title": "Admin Login",
            "org_name": settings.org_name,
            "logo_url": settings.logo_url,
            "error_message": error_message,
            "username": login_form.username,
            "csrf_token": rotate_csrf_token(request),
        }
        response = templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context=context,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
        apply_admin_cache_headers(response)
        return response

    login_admin(request, settings)
    logger.info("Admin login succeeded.", extra={"event": "admin_login_success"})
    return RedirectResponse(url=request.url_for("admin_orders"), status_code=status.HTTP_303_SEE_OTHER)


@router.get("/orders", name="admin_orders")
async def admin_orders_page(request: Request, db: Session = Depends(get_db), _: None = Depends(require_admin)):
    settings = get_settings()
    orders = db.scalars(select(Order).order_by(Order.created_at.desc())).all()
    context = {
        "request": request,
        "title": "Admin Orders",
        "org_name": settings.org_name,
        "logo_url": settings.logo_url,
        "orders": orders,
        "statuses": ORDER_STATUSES,
        "csrf_token": rotate_csrf_token(request),
    }
    response = templates.TemplateResponse(
        request=request,
        name="admin_orders.html",
        context=context,
    )
    apply_admin_cache_headers(response)
    return response


@router.post("/orders/{order_id}/status", name="admin_update_order_status")
async def admin_update_order_status(
    request: Request,
    order_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    form = await request.form()
    if not validate_csrf_token(request, form.get("csrf_token")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request.")

    try:
        status_update = OrderStatusUpdate.model_validate({"status": form.get("status", "")})
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status.") from exc

    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    order.status = status_update.status
    db.add(order)
    db.commit()

    logger.info(
        "Order status updated.",
        extra={
            "event": "order_status_updated",
            "order_id": order.id,
            "status": order.status,
        },
    )

    return RedirectResponse(url=request.url_for("admin_orders"), status_code=status.HTTP_303_SEE_OTHER)


@router.get("/orders/export", name="admin_export_orders")
async def admin_export_orders(
    request: Request,
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    orders = db.scalars(select(Order).order_by(Order.created_at.desc())).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "full_name",
            "email",
            "phone",
            "gift_choice",
            "quantity",
            "shipping_address",
            "notes",
            "consent_given",
            "status",
            "email_notification_status",
            "created_at",
            "updated_at",
        ]
    )
    for order in orders:
        writer.writerow(
            [
                order.id,
                order.full_name,
                order.email,
                order.phone or "",
                order.gift_choice,
                order.quantity,
                order.shipping_address,
                order.notes or "",
                order.consent_given,
                order.status,
                order.email_notification_status,
                order.created_at.isoformat(),
                order.updated_at.isoformat(),
            ]
        )

    response = Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="gift-orders.csv"'},
    )
    apply_admin_cache_headers(response)
    return response


@router.post("/logout", name="admin_logout")
async def admin_logout_submit(request: Request, _: None = Depends(require_admin)):
    form = await request.form()
    if not validate_csrf_token(request, form.get("csrf_token")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request.")

    logout_admin(request)
    return RedirectResponse(url=request.url_for("admin_login"), status_code=status.HTTP_303_SEE_OTHER)
