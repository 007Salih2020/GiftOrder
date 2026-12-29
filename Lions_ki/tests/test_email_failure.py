"""Email failure must not block order creation."""
from __future__ import annotations

from app import email_service


def test_order_saved_when_email_fails(client, extract_csrf, monkeypatch):
    def boom(_order):
        return "failed"

    monkeypatch.setattr(email_service, "send_order_notification", boom)
    # Also patch the imported reference inside the public router:
    from app.routers import public as public_router

    monkeypatch.setattr(public_router, "send_order_notification", boom)

    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = {
        "csrf_token": csrf,
        "full_name": "Mail Fail",
        "email": "mailfail@example.com",
        "phone": "",
        "gift_choice": "Gift Card",
        "quantity": "1",
        "shipping_address": "1 Test Lane, Testville",
        "notes": "",
        "consent_given": "on",
        "website": "",
    }
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code in (302, 303)
    assert "/confirmation" in r2.headers["location"]
