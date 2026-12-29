"""Public form: index, valid submission, confirmation."""
from __future__ import annotations


def test_homepage_loads(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Pick Your Christmas Gift" in r.text
    assert 'src="/static/christmas-fireplace.jpg"' in r.text


def test_valid_order_succeeds(client, extract_csrf):
    r = client.get("/orders")
    csrf = extract_csrf(r.text)

    payload = {
        "csrf_token": csrf,
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "+1 555 0100",
        "gift_choice": "Gift Basket",
        "quantity": "2",
        "shipping_address": "123 Main Street, Anytown",
        "notes": "Please wrap.",
        "consent_given": "on",
        "website": "",
    }
    r2 = client.post("/orders", data=payload, follow_redirects=False)
    assert r2.status_code in (302, 303)
    assert "/confirmation" in r2.headers["location"]

    r3 = client.get(r2.headers["location"])
    assert r3.status_code == 200
    assert "Thank you" in r3.text
    assert "Gift Basket" in r3.text
