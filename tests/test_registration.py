from werkzeug.security import check_password_hash

from database.db import get_db


def _users_with_email(email):
    conn = get_db()
    try:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchall()
    finally:
        conn.close()


def _register(client, **overrides):
    data = {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "password": "secret123",
    }
    data.update(overrides)
    return client.post("/register", data=data)


def test_register_page_renders(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b"Create your account" in response.data
    assert b'action="/register"' in response.data


def test_register_creates_user_with_hashed_password(client):
    response = _register(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    users = _users_with_email("asha@example.com")
    assert len(users) == 1
    assert users[0]["name"] == "Asha Rao"
    assert users[0]["password_hash"] != "secret123"
    assert check_password_hash(users[0]["password_hash"], "secret123")


def test_duplicate_email_is_rejected(client):
    _register(client)
    response = _register(client, name="Someone Else")

    assert response.status_code == 400
    assert b"already exists" in response.data
    assert len(_users_with_email("asha@example.com")) == 1


def test_duplicate_email_is_case_insensitive(client):
    _register(client)
    response = _register(client, email="ASHA@example.com")

    assert response.status_code == 400
    assert b"already exists" in response.data
    assert len(_users_with_email("asha@example.com")) == 1


def test_short_password_is_rejected(client):
    response = _register(client, password="abc1234")

    assert response.status_code == 400
    assert b"at least 8" in response.data
    assert _users_with_email("asha@example.com") == []


def test_missing_name_is_rejected(client):
    response = _register(client, name="   ")

    assert response.status_code == 400
    assert b"full name" in response.data
    assert _users_with_email("asha@example.com") == []


def test_invalid_email_is_rejected(client):
    response = _register(client, email="not-an-email")

    assert response.status_code == 400
    assert b"valid email" in response.data
    assert _users_with_email("not-an-email") == []


def test_form_keeps_name_and_email_but_not_password(client):
    response = _register(client, password="short")

    assert b'value="Asha Rao"' in response.data
    assert b'value="asha@example.com"' in response.data
    assert b"short" not in response.data


def test_seeded_demo_user_still_exists(client):
    users = _users_with_email("demo@spendly.com")

    assert len(users) == 1
    assert check_password_hash(users[0]["password_hash"], "demo123")
