from __future__ import annotations


def test_admin_page_requires_authentication(client):
    response = client.get("/admin/orders", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/admin/login"


def test_admin_login_works_with_valid_credentials(client, admin_credentials, extract_csrf_token):
    username, password_value = admin_credentials
    csrf_token = extract_csrf_token(client.get("/admin/login").text)

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": username,
            "password": password_value,
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Submitted gift orders" in response.text


def test_admin_login_rejects_invalid_credentials(client, extract_csrf_token):
    csrf_token = extract_csrf_token(client.get("/admin/login").text)

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": "admin",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401
    assert "Invalid credentials." in response.text


def test_csv_export_requires_authentication(client):
    response = client.get("/admin/orders/export", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/admin/login"
