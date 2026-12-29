from __future__ import annotations

from sqlalchemy import select

from app.models import Order


def test_sql_injection_like_input_is_treated_as_data(client, db_session, extract_csrf_token):
    csrf_token = extract_csrf_token(client.get("/").text)
    suspicious_name = "Robert'); DROP TABLE orders;--"

    response = client.post(
        "/order",
        data={
            "csrf_token": csrf_token,
            "full_name": suspicious_name,
            "email": "robert@example.com",
            "phone": "",
            "gift_choice": "Gift Basket",
            "quantity": "1",
            "shipping_address": "123 Harbor Road, Springfield, CA 90210",
            "notes": "SQL should be stored as plain text.",
            "consent_given": "true",
            "honeypot": "",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    orders = db_session.scalars(select(Order)).all()
    assert len(orders) == 1
    assert orders[0].full_name == suspicious_name
