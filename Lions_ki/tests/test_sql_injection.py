"""SQL-injection-style payloads must be safely treated as data by the ORM."""
from __future__ import annotations

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Order


def test_sql_injection_input_is_stored_as_text(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    nasty = "Robert'); DROP TABLE orders;--"
    payload = {
        "csrf_token": csrf,
        "full_name": nasty,
        "email": "robert@example.com",
        "phone": "",
        "gift_choice": "Flowers",
        "quantity": "1",
        "shipping_address": "Some address that is at least ten chars",
        "notes": "",
        "consent_given": "on",
        "website": "",
    }
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code in (302, 303)

    # The orders table must still exist and contain the input verbatim.
    with SessionLocal() as db:
        rows = db.execute(select(Order).where(Order.email == "robert@example.com")).scalars().all()
        assert len(rows) >= 1
        assert any(o.full_name == nasty for o in rows)
