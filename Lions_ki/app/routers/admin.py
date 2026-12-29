"""Admin routes: login, dashboard, status update, CSV export, reports."""
from __future__ import annotations

import csv
import io
import logging
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (
    authenticate_admin,
    is_session_valid,
    login_session,
    logout_session,
)
from app.config import get_settings
from app.csrf import (
    get_or_create_csrf_token,
    rotate_csrf_token,
    validate_csrf_token,
)
from app.database import get_db
from app.models import ORDER_STATUSES, Order
from app.rate_limiter import limiter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin")


def _require_login_or_redirect(request: Request) -> RedirectResponse | None:
    if not is_session_valid(request):
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)
    return None


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request) -> HTMLResponse:
    templates = request.app.state.templates
    if is_session_valid(request):
        return RedirectResponse(url="/admin/orders", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        "admin_login.html",
        {
            "request": request,
            "csrf_token": get_or_create_csrf_token(request),
            "error": None,
        },
    )


@router.post("/login")
@limiter.limit(lambda: get_settings().RATE_LIMIT_ADMIN)
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(default=""),
):
    templates = request.app.state.templates
    validate_csrf_token(request, csrf_token)

    if authenticate_admin(username, password):
        login_session(request, username)
        rotate_csrf_token(request)
        logger.info("Admin login success user=%s", username)
        return RedirectResponse(url="/admin/orders", status_code=status.HTTP_303_SEE_OTHER)

    logger.info("Admin login failure (generic)")
    return templates.TemplateResponse(
        "admin_login.html",
        {
            "request": request,
            "csrf_token": get_or_create_csrf_token(request),
            "error": "Invalid credentials",
        },
        status_code=status.HTTP_401_UNAUTHORIZED,
    )


@router.post("/logout")
async def logout(request: Request, csrf_token: str = Form(default="")):
    validate_csrf_token(request, csrf_token)
    logout_session(request)
    rotate_csrf_token(request)
    return RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/orders", response_class=HTMLResponse)
async def orders_list(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    redirect = _require_login_or_redirect(request)
    if redirect is not None:
        return redirect  # type: ignore[return-value]

    templates = request.app.state.templates
    stmt = select(Order).order_by(Order.created_at.desc())
    orders = db.execute(stmt).scalars().all()
    return templates.TemplateResponse(
        "admin_orders.html",
        {
            "request": request,
            "orders": orders,
            "csrf_token": get_or_create_csrf_token(request),
            "statuses": ORDER_STATUSES,
        },
    )


@router.post("/orders/{order_id}/status")
async def update_order_status(
    request: Request,
    order_id: int,
    new_status: str = Form(...),
    csrf_token: str = Form(default=""),
    db: Session = Depends(get_db),
):
    redirect = _require_login_or_redirect(request)
    if redirect is not None:
        return redirect

    validate_csrf_token(request, csrf_token)

    if new_status not in ORDER_STATUSES:
        return RedirectResponse(url="/admin/orders", status_code=status.HTTP_303_SEE_OTHER)

    order = db.get(Order, order_id)
    if order is None:
        return RedirectResponse(url="/admin/orders", status_code=status.HTTP_303_SEE_OTHER)

    old_status = order.status
    order.status = new_status
    order.updated_at = datetime.now(timezone.utc)
    db.commit()
    logger.info(
        "Order status changed order_id=%s old=%s new=%s", order.id, old_status, new_status
    )
    return RedirectResponse(url="/admin/orders", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/orders.csv")
async def export_csv(request: Request, db: Session = Depends(get_db)):
    redirect = _require_login_or_redirect(request)
    if redirect is not None:
        return redirect

    stmt = select(Order).order_by(Order.created_at.asc())
    orders = db.execute(stmt).scalars().all()

    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL)
    writer.writerow(
        [
            "id",
            "created_at_utc",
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
        ]
    )
    for o in orders:
        writer.writerow(
            [
                o.id,
                o.created_at.isoformat(),
                o.full_name,
                o.email,
                o.phone or "",
                o.gift_choice,
                o.quantity,
                o.shipping_address,
                o.notes or "",
                "yes" if o.consent_given else "no",
                o.status,
                o.email_notification_status,
            ]
        )

    buf.seek(0)
    filename = f"gift_orders_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/reports", response_class=HTMLResponse)
async def reports(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Server-rendered reporting view (FastAPI - no Streamlit)."""
    redirect = _require_login_or_redirect(request)
    if redirect is not None:
        return redirect  # type: ignore[return-value]

    templates = request.app.state.templates
    stmt = select(Order)
    orders = db.execute(stmt).scalars().all()

    total = len(orders)
    by_status = Counter(o.status for o in orders)
    by_gift = Counter(o.gift_choice for o in orders)
    quantity_total = sum(o.quantity for o in orders)

    # Last 14 days bucket
    today = datetime.now(timezone.utc).date()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    per_day = {d.isoformat(): 0 for d in days}
    for o in orders:
        key = o.created_at.date().isoformat()
        if key in per_day:
            per_day[key] += 1

    # Build pre-computed bar widths so the template doesn't need JS.
    max_status = max(by_status.values(), default=0)
    max_gift = max(by_gift.values(), default=0)
    max_day = max(per_day.values(), default=0)

    status_rows = [
        {
            "label": s,
            "count": by_status.get(s, 0),
            "pct": int(round((by_status.get(s, 0) / max_status) * 100)) if max_status else 0,
        }
        for s in ORDER_STATUSES
    ]
    gift_rows = [
        {
            "label": g,
            "count": c,
            "pct": int(round((c / max_gift) * 100)) if max_gift else 0,
        }
        for g, c in by_gift.most_common()
    ]
    day_rows = [
        {
            "label": d,
            "count": per_day[d],
            "pct": int(round((per_day[d] / max_day) * 100)) if max_day else 0,
        }
        for d in per_day
    ]

    return templates.TemplateResponse(
        "admin_reports.html",
        {
            "request": request,
            "csrf_token": get_or_create_csrf_token(request),
            "total": total,
            "quantity_total": quantity_total,
            "status_rows": status_rows,
            "gift_rows": gift_rows,
            "day_rows": day_rows,
        },
    )
