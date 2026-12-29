from __future__ import annotations

from sqlalchemy import select

from app.models import Order


def test_email_failure_does_not_prevent_order_storage(
    client,
    db_session,
    extract_csrf_token,
    monkeypatch,
):
    monkeypatch.setattr("app.routers.public.send_new_order_notification", lambda order, settings: "failed")

    csrf_token = extract_csrf_token(client.get("/").text)
    response = client.post(
        "/order",
        data={
            "csrf_token": csrf_token,
            "full_name": "Jordan Rivera",
            "email": "jordan@example.com",
            "phone": "",
            "gift_choice": "Gift Basket",
            "quantity": "1",
            "shipping_address": "123 Harbor Road, Springfield, CA 90210",
            "notes": "",
            "consent_given": "true",
            "honeypot": "",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    order = db_session.scalars(select(Order)).one()
    assert order.email_notification_status == "failed"
