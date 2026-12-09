"""Unit tests for MobStore.

The database layer is stubbed, so these run without PostgreSQL and focus on
the security-critical behaviour: CSRF enforcement, auth gates, session
handling, fail-closed production config, and input helpers.
"""

import os
import subprocess
import sys

import pytest
from werkzeug.security import generate_password_hash

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import app as mobstore  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    # Never touch a real database from unit tests.
    monkeypatch.setattr(mobstore, "ensure_schema", lambda: None)
    monkeypatch.setattr(mobstore, "query_one", lambda *a, **k: None)
    mobstore.app.config["TESTING"] = True
    with mobstore.app.test_client() as test_client:
        yield test_client


def _csrf(client):
    """Prime a session and return its CSRF token (as a browser would after a GET)."""
    client.get("/login")
    with client.session_transaction() as sess:
        return sess["_csrf_token"]


# --- Pure helpers ---------------------------------------------------------


@pytest.mark.parametrize(
    "url, expected",
    [
        ("", True),
        ("https://cdn.example.com/phone.png", True),
        ("http://cdn.example.com/phone.png", True),
        ("javascript:alert(1)", False),
        ("data:text/html;base64,AAAA", False),
        ("ftp://example.com/file", False),
        ("https://", False),
        ("not a url", False),
    ],
)
def test_is_safe_http_url(url, expected):
    assert mobstore.is_safe_http_url(url) is expected


def test_format_currency_uses_thousands_separators():
    assert mobstore.format_currency(134900) == "134,900"
    assert mobstore.format_currency(999) == "999"
    assert mobstore.format_currency("64999") == "64,999"


def test_generate_imei_is_a_15_digit_number():
    for _ in range(50):
        imei = mobstore.generate_imei()
        assert len(imei) == 15
        assert imei.isdigit()
        assert imei[0] != "0"


def test_generate_imei_is_not_constant():
    assert len({mobstore.generate_imei() for _ in range(20)}) > 1


def test_normalize_product_fills_missing_fields():
    product = mobstore.normalize_product({"stock": None, "description": "", "image_url": None})
    assert product["stock"] == 0
    assert product["description"]
    assert product["image_url"] == mobstore.DEFAULT_IMAGE


def test_normalize_product_keeps_existing_values():
    product = mobstore.normalize_product({"stock": 7, "description": "Nice", "image_url": "https://x.test/a.png"})
    assert product == {"stock": 7, "description": "Nice", "image_url": "https://x.test/a.png"}


def test_normalize_product_passes_through_none():
    assert mobstore.normalize_product(None) is None


def test_status_whitelists_are_closed_sets():
    assert "Shipped" in mobstore.ALLOWED_ORDER_STATUSES
    assert "Hacked" not in mobstore.ALLOWED_ORDER_STATUSES
    assert "Resolved" in mobstore.ALLOWED_SERVICE_STATUSES
    assert ".svg" not in mobstore.ALLOWED_IMAGE_EXTS
    assert ".php" not in mobstore.ALLOWED_IMAGE_EXTS


# --- Fail-closed production configuration --------------------------------


def test_production_refuses_to_start_with_weak_secret_key():
    env = {**os.environ, "FLASK_ENV": "production", "SECRET_KEY": "too-short"}
    result = subprocess.run(
        [sys.executable, "-c", "import app"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_production_starts_with_strong_secret_key():
    env = {**os.environ, "FLASK_ENV": "production", "SECRET_KEY": "x" * 40}
    result = subprocess.run(
        [sys.executable, "-c", "import app"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


# --- CSRF protection ------------------------------------------------------


def test_post_without_csrf_token_is_rejected(client):
    response = client.post("/login", data={"email": "a@b.test", "password": "pw"})
    assert response.status_code == 403


def test_post_with_wrong_csrf_token_is_rejected(client):
    _csrf(client)
    response = client.post("/login", data={"email": "a@b.test", "password": "pw", "csrf_token": "forged"})
    assert response.status_code == 403


def test_csrf_token_is_stable_within_a_session(client):
    first = _csrf(client)
    client.get("/login")
    with client.session_transaction() as sess:
        assert sess["_csrf_token"] == first


def test_csrf_header_is_accepted_as_alternative_to_form_field(client):
    token = _csrf(client)
    response = client.post("/login", data={"email": "a@b.test", "password": "pw"}, headers={"X-CSRF-Token": token})
    assert response.status_code == 200  # reached the handler; bad credentials re-render the form


# --- Authentication & authorization --------------------------------------


def test_valid_login_sets_session_and_redirects_to_store(client, monkeypatch):
    user = {"id": 42, "email": "asha@example.com", "name": "Asha", "password": generate_password_hash("correct-horse")}
    monkeypatch.setattr(mobstore, "query_one", lambda *a, **k: user)
    token = _csrf(client)

    response = client.post(
        "/login",
        data={"email": "Asha@Example.com", "password": "correct-horse", "csrf_token": token},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/store")
    with client.session_transaction() as sess:
        assert sess["user_id"] == 42
        assert sess["user_name"] == "Asha"


def test_login_rotates_the_session_to_prevent_fixation(client, monkeypatch):
    user = {"id": 1, "email": "a@b.test", "name": "A", "password": generate_password_hash("pw12345678")}
    monkeypatch.setattr(mobstore, "query_one", lambda *a, **k: user)
    with client.session_transaction() as sess:
        sess["attacker_planted"] = "value"
    token = _csrf(client)

    client.post("/login", data={"email": "a@b.test", "password": "pw12345678", "csrf_token": token})

    with client.session_transaction() as sess:
        assert "attacker_planted" not in sess


def test_wrong_password_does_not_log_in(client, monkeypatch):
    user = {"id": 1, "email": "a@b.test", "name": "A", "password": generate_password_hash("right-password")}
    monkeypatch.setattr(mobstore, "query_one", lambda *a, **k: user)
    token = _csrf(client)

    response = client.post("/login", data={"email": "a@b.test", "password": "wrong", "csrf_token": token})

    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_unknown_user_does_not_log_in(client):
    token = _csrf(client)
    response = client.post("/login", data={"email": "ghost@b.test", "password": "x", "csrf_token": token})
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


@pytest.mark.parametrize("path", ["/cart", "/orders", "/checkout"])
def test_customer_pages_require_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_cart_mutation_requires_login(client):
    token = _csrf(client)
    response = client.post("/add_to_cart/1", data={"csrf_token": token})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


@pytest.mark.parametrize("path", ["/admin_dashboard", "/admin/product/1/edit"])
def test_admin_pages_redirect_anonymous_users_to_admin_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin")


def test_regular_customer_session_cannot_access_admin(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 7
    response = client.get("/admin_dashboard")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin")


def test_admin_delete_requires_csrf_and_admin(client):
    assert client.post("/delete_product/1").status_code == 403
    token = _csrf(client)
    response = client.post("/delete_product/1", data={"csrf_token": token})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin")


def test_logout_clears_session(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 7
    response = client.get("/logout")
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert "user_id" not in sess


# --- Security headers & error handling -----------------------------------


def test_security_headers_are_set(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_session_cookie_is_httponly_and_samesite(client):
    response = client.get("/login")
    cookie = response.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_unhandled_errors_do_not_leak_internals(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("password=hunter2 host=db.internal")

    monkeypatch.setattr(mobstore, "query_all", boom)
    client.application.config["PROPAGATE_EXCEPTIONS"] = False
    response = client.get("/store")
    assert response.status_code == 500
    body = response.get_data(as_text=True)
    assert "hunter2" not in body
    assert "db.internal" not in body


def test_unknown_route_returns_404(client):
    assert client.get("/definitely-not-a-page").status_code == 404
