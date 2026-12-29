"""Admin authentication, dashboard access, CSV export."""
from __future__ import annotations


def _login(client, extract_csrf, admin_credentials):
    r = client.get("/admin/login")
    assert r.status_code == 200
    csrf = extract_csrf(r.text)
    user, password = admin_credentials
    r2 = client.post(
        "/admin/login",
        data={"username": user, "password": password, "csrf_token": csrf},
        follow_redirects=False,
    )
    return r2


def test_admin_pages_require_auth(client):
    r = client.get("/admin/orders", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert "/admin/login" in r.headers["location"]


def test_admin_login_valid(client, extract_csrf, admin_credentials):
    r = _login(client, extract_csrf, admin_credentials)
    assert r.status_code in (302, 303)
    assert r.headers["location"].endswith("/admin/orders")

    # Follow up: /admin/orders is now reachable.
    r2 = client.get("/admin/orders")
    assert r2.status_code == 200
    assert "Orders" in r2.text


def test_admin_login_invalid(client, extract_csrf):
    r = client.get("/admin/login")
    csrf = extract_csrf(r.text)
    r2 = client.post(
        "/admin/login",
        data={"username": "admin", "password": "wrong", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r2.status_code == 401
    assert "Invalid credentials" in r2.text


def test_csv_export_requires_auth(client):
    r = client.get("/admin/orders.csv", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert "/admin/login" in r.headers["location"]


def test_csv_export_after_login(client, extract_csrf, admin_credentials):
    _login(client, extract_csrf, admin_credentials)
    r = client.get("/admin/orders.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "id" in r.text.splitlines()[0]


def test_reports_requires_auth(client):
    r = client.get("/admin/reports", follow_redirects=False)
    assert r.status_code in (302, 303)
