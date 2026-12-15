from database.db import get_db


def _login(client, **overrides):
    data = {
        "email": "demo@spendly.com",
        "password": "demo123",
    }
    data.update(overrides)
    return client.post("/login", data=data)


def _register(client, **overrides):
    data = {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "password": "secret123",
    }
    data.update(overrides)
    return client.post("/register", data=data)


def _session(client):
    with client.session_transaction() as sess:
        return dict(sess)


def _table_counts():
    conn = get_db()
    try:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        expenses = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        return users, expenses
    finally:
        conn.close()


def test_login_page_renders(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b'action="/login"' in response.data
    assert b'name="email"' in response.data
    assert b'name="password"' in response.data


def test_demo_user_can_log_in(client):
    response = _login(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")

    session = _session(client)
    assert session["user_name"] == "Demo User"
    assert session["user_id"]


def test_login_is_case_insensitive_on_email(client):
    response = _login(client, email="DEMO@SPENDLY.COM")

    assert response.status_code == 302
    assert _session(client).get("user_name") == "Demo User"


def test_wrong_password_is_rejected(client):
    response = _login(client, password="wrong-pass")

    assert response.status_code == 400
    assert b"Invalid email or password." in response.data
    assert "user_id" not in _session(client)


def test_unknown_email_is_rejected_with_generic_message(client):
    response = _login(client, email="nobody@example.com")

    assert response.status_code == 400
    assert b"Invalid email or password." in response.data
    assert "user_id" not in _session(client)


def test_missing_email_is_rejected(client):
    response = _login(client, email="")

    assert response.status_code == 400
    assert b"Please enter your email and password." in response.data
    assert "user_id" not in _session(client)


def test_missing_password_is_rejected(client):
    response = _login(client, password="")

    assert response.status_code == 400
    assert b"Please enter your email and password." in response.data
    assert "user_id" not in _session(client)


def test_failed_login_keeps_email_but_not_password(client):
    response = _login(client, password="wrong-pass")

    assert b'value="demo@spendly.com"' in response.data
    assert b"wrong-pass" not in response.data


def test_registered_account_can_log_in(client):
    _register(client)

    response = _login(client, email="asha@example.com", password="secret123")

    assert response.status_code == 302
    assert _session(client).get("user_name") == "Asha Rao"


def test_navbar_reflects_login_state(client):
    logged_out = client.get("/")
    assert b"Sign in" in logged_out.data
    assert b"Get started" in logged_out.data

    _login(client)

    logged_in = client.get("/")
    assert b"Demo User" in logged_in.data
    assert b"Sign out" in logged_in.data
    assert b"Get started" not in logged_in.data


def test_logout_clears_session_and_redirects(client):
    _login(client)

    response = client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    assert "user_id" not in _session(client)

    home = client.get("/")
    assert b"Get started" in home.data
    assert b"Sign out" not in home.data


def test_logout_while_logged_out_redirects(client):
    response = client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_login_does_not_write_to_database(client):
    before = _table_counts()

    _login(client)

    assert _table_counts() == before


def test_logged_in_user_is_redirected_from_login(client):
    _login(client)

    response = client.get("/login")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_logged_in_user_is_redirected_from_register(client):
    _login(client)

    response = client.get("/register")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_logged_in_user_cannot_register_another_account(client):
    _login(client)
    users_before = _table_counts()[0]

    response = _register(client, email="another@example.com")

    assert response.status_code == 302
    assert _table_counts()[0] == users_before


def test_landing_hides_signup_ctas_when_logged_in(client):
    logged_out = client.get("/")
    assert b"Create free account" in logged_out.data

    _login(client)

    logged_in = client.get("/")
    assert b"Create free account" not in logged_in.data
    assert b"Sign out" in logged_in.data
