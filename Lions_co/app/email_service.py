from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import Settings
from app.models import Order


logger = logging.getLogger("gift_order.email")


def build_order_notification_message(order: Order, settings: Settings) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = f"New Gift Order from {order.full_name}"
    message["From"] = settings.smtp_from_address
    message["To"] = settings.organizer_email

    submitted_at = order.created_at.isoformat()
    admin_url = f"{settings.base_url.rstrip('/')}/admin/orders"
    notes_line = order.notes if order.notes else "No notes provided."
    phone_line = order.phone if order.phone else "Not provided."

    message.set_content(
        "\n".join(
            [
                "A new gift order has been submitted.",
                "",
                f"Order ID: {order.id}",
                f"Member name: {order.full_name}",
                f"Member email: {order.email}",
                f"Phone: {phone_line}",
                f"Gift selected: {order.gift_choice}",
                f"Quantity: {order.quantity}",
                "Shipping address:",
                order.shipping_address,
                "",
                "Notes:",
                notes_line,
                "",
                f"Submitted at (UTC): {submitted_at}",
                f"Review in admin dashboard: {admin_url}",
            ]
        )
    )
    return message


def send_new_order_notification(order: Order, settings: Settings) -> str:
    if not settings.smtp_configured:
        logger.info(
            "SMTP not configured; skipping outbound email.",
            extra={
                "event": "email_notification_skipped",
                "order_id": order.id,
                "reason": "smtp_not_configured",
            },
        )
        return "skipped"

    message = build_order_notification_message(order, settings)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.ehlo()
            if settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        logger.warning(
            "Failed to send order notification email.",
            extra={
                "event": "email_notification_failed",
                "order_id": order.id,
                "error_type": exc.__class__.__name__,
            },
        )
        return "failed"

    logger.info(
        "Order notification email sent.",
        extra={"event": "email_notification_sent", "order_id": order.id},
    )
    return "sent"
