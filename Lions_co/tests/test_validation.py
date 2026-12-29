from __future__ import annotations

from sqlalchemy import select

from app.models import Order


def test_missing_csrf_token_is_rejected(client):
    response = client.post(
        "/order",
        data={
            "full_name": "Jordan Rivera",
            "email": "jordan@example.com",
            "gift_choice": "Gift Basket",
            "quantity": "1",
            "shipping_address": "123 Harbor Road, Springfield, CA 90210",
            "consent_given": "true",
            "honeypot": "",
        },
    )

    assert response.status_code == 400
    assert "Invalid request." in response.text


def test_invalid_input_is_rejected(client, extract_csrf_token):
    csrf_token = extract_csrf_token(client.get("/").text)

    response = client.post(
        "/order",
        data={
            "csrf_token": csrf_token,
            "full_name": "J",
            "email": "not-an-email",
            "phone": "bad-phone*value",
            "gift_choice": "Gift Basket",
            "quantity": "99",
            "shipping_address": "short",
            "notes": "x" * 301,
            "consent_given": "true",
            "honeypot": "",
        },
    )

    assert response.status_code == 400
    assert "Please correct the highlighted fields" in response.text
    assert "Phone may only contain" in response.text


def test_invalid_gift_choice_is_rejected(client, extract_csrf_token):
    csrf_token = extract_csrf_token(client.get("/").text)

    response = client.post(
        "/order",
        data={
            "csrf_token": csrf_token,
            "full_name": "Jordan Rivera",
            "email": "jordan@example.com",
            "phone": "",
            "gift_choice": "Free Money",
            "quantity": "1",
            "shipping_address": "123 Harbor Road, Springfield, CA 90210",
            "notes": "",
            "consent_given": "true",
            "honeypot": "",
        },
    )

    assert response.status_code == 400
    assert "Select a valid gift option." in response.text


def test_missing_consent_is_rejected(client, extract_csrf_token):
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
            "honeypot": "",
        },
    )

    assert response.status_code == 400
    assert "Consent is required." in response.text


def test_honeypot_submission_is_rejected_without_storage(client, db_session, extract_csrf_token):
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
            "honeypot": "I am a bot",
        },
    )

    assert response.status_code == 200
    assert "Your request has been received." in response.text
    assert db_session.scalars(select(Order)).all() == []
