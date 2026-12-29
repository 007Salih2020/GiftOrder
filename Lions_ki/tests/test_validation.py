"""Validation, CSRF, gift choice, consent, honeypot."""
from __future__ import annotations


def _base_payload(csrf: str) -> dict:
    return {
        "csrf_token": csrf,
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "",
        "gift_choice": "Gift Basket",
        "quantity": "1",
        "shipping_address": "123 Main Street, Anytown",
        "notes": "",
        "consent_given": "on",
        "website": "",
    }


def test_missing_csrf_is_rejected(client):
    r = client.get("/orders")
    assert r.status_code == 200
    payload = _base_payload(csrf="")
    r2 = client.post("/orders", data=payload)
    assert r2.status_code == 400


def test_invalid_email_is_rejected(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = _base_payload(csrf)
    payload["email"] = "not-an-email"
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code == 400


def test_invalid_gift_choice_is_rejected(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = _base_payload(csrf)
    payload["gift_choice"] = "Pony"
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code == 400


def test_missing_consent_is_rejected(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = _base_payload(csrf)
    payload.pop("consent_given")
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code == 400


def test_quantity_out_of_range_is_rejected(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = _base_payload(csrf)
    payload["quantity"] = "999"
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code == 400


def test_honeypot_silently_discards(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)
    payload = _base_payload(csrf)
    payload["website"] = "http://spam"  # bots fill this hidden field
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    # Generic redirect, no error leaked.
    assert r2.status_code in (302, 303)
    assert "/confirmation" in r2.headers["location"]
