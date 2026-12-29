"""SMTP email notifications for new orders."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings
from app.models import Order

logger = logging.getLogger(__name__)


def _format_body(order: Order, base_url: str) -> str:
    phone_line = f"Phone: {order.phone}\n" if order.phone else ""
    notes_line = f"Notes: {order.notes}\n" if order.notes else ""
    return (
        f"A new gift order has been submitted.\n\n"
        f"Order ID: {order.id}\n"
        f"Submitted at (UTC): {order.created_at.isoformat()}\n"
        f"Member: {order.full_name}\n"
        f"Email: {order.email}\n"
        f"{phone_line}"
        f"Gift: {order.gift_choice}\n"
        f"Quantity: {order.quantity}\n"
        f"Shipping address:\n{order.shipping_address}\n"
        f"{notes_line}"
        f"\n"
        f"Review and update this order in the admin dashboard:\n"
        f"{base_url.rstrip('/')}/admin/orders\n"
    )


def send_order_notification(order: Order) -> str:
    """Attempt to send an organizer notification email.

    Returns the new ``email_notification_status`` value (``sent``,
    ``not_configured``, or ``failed``). Never raises - failures are logged
    safely without leaking SMTP credentials.
    """
    settings = get_settings()

    if not settings.SMTP_HOST or not settings.ORGANIZER_EMAIL:
        logger.info(
            "SMTP not configured; skipping email for order_id=%s", order.id
        )
        return "not_configured"

    msg = EmailMessage()
    msg["Subject"] = f"New Gift Order from {order.full_name}"
    msg["From"] = settings.SMTP_FROM_ADDRESS or settings.SMTP_USERNAME or "no-reply@example.com"
    msg["To"] = settings.ORGANIZER_EMAIL
    msg.set_content(_format_body(order, settings.BASE_URL))

    try:
        if settings.SMTP_USE_TLS:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                if settings.SMTP_USERNAME:
                    smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
                if settings.SMTP_USERNAME:
                    smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        logger.info("Order notification sent for order_id=%s", order.id)
        return "sent"
    except Exception:  # noqa: BLE001 - we intentionally swallow & log
        # Do NOT include exception details: they may contain SMTP creds / hosts.
        logger.exception("Failed to send order notification for order_id=%s", order.id)
        return "failed"
