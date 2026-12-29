from __future__ import annotations

from sqlalchemy import select

from app.models import Order


def test_homepage_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Place a gift order" in response.text
    assert "Test Lions" in response.text


def test_homepage_contains_csrf_token(client, extract_csrf_token):
    response = client.get("/")

    token = extract_csrf_token(response.text)

    assert token


def test_valid_order_submission_succeeds(client, db_session, extract_csrf_token):
    csrf_token = extract_csrf_token(client.get("/").text)

    response = client.post(
        "/order",
        data={
            "csrf_token": csrf_token,
            "full_name": "Jordan Rivera",
            "email": "jordan@example.com",
            "phone": "+1 (555) 123-4567",
            "gift_choice": "Gift Basket",
            "quantity": "2",
            "shipping_address": "123 Harbor Road, Springfield, CA 90210",
            "notes": "Please include a handwritten card.",
            "consent_given": "true",
            "honeypot": "",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "/confirmation/" in response.headers["location"]

    follow_up = client.get(response.headers["location"])
    assert follow_up.status_code == 200
    assert "Order ID" in follow_up.text
    assert "Gift Basket" in follow_up.text
    assert "shipping address" in follow_up.text.lower()

    orders = db_session.scalars(select(Order)).all()
    assert len(orders) == 1
    assert orders[0].gift_choice == "Gift Basket"
    assert orders[0].email_notification_status == "skipped"
