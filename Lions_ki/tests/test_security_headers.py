"""Security headers must be present on every response."""
from __future__ import annotations


def test_security_headers_present(client):
    r = client.get("/")
    assert r.status_code == 200
    h = r.headers
    assert "content-security-policy" in {k.lower() for k in h.keys()}
    assert h.get("X-Content-Type-Options") == "nosniff"
    assert h.get("X-Frame-Options") == "DENY"
    assert "Referrer-Policy" in h
    assert "Permissions-Policy" in h
