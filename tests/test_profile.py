import re
from datetime import date, datetime
from pathlib import Path

from database.db import get_db

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"


def _login(client, email=DEMO_EMAIL, password=DEMO_PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def _register(
    client, name="Asha Rao", email="asha@example.com", password="secret123"
):
    return client.post(
        "/register", data={"name": name, "email": email, "password": password}
    )


def _table_counts():
    conn = get_db()
    try:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        expenses = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        return users, expenses
    finally:
        conn.close()


def _user_id(email):
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def _insert_expense(user_id, amount, category="Food", description="Inserted row"):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, date.today().isoformat(), description),
        )
        conn.commit()
    finally:
        conn.close()


def _profile_html(client):
    _login(client)
    return client.get("/profile").data


def test_login_redirects_to_profile(client):
    response = _login(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_profile_redirects_anonymous_visitor(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_renders_for_logged_in_user(client):
    _login(client)

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Your profile" in response.data


def test_profile_shows_identity_card_of_signed_in_user(client):
    html = _profile_html(client)

    assert b"Demo User" in html
    assert b"demo@spendly.com" in html
    assert b'class="profile-avatar"' in html
    assert b">DU<" in html
    assert b"Member since" in html
    assert datetime.now().strftime("%B %Y").encode() in html


def test_profile_shows_signed_in_user_not_demo(client):
    _register(client)
    _login(client, email="asha@example.com", password="secret123")

    html = client.get("/profile").data

    assert b"Asha Rao" in html
    assert b"asha@example.com" in html
    assert b"demo@spendly.com" not in html
    assert b"Demo User" not in html


def test_profile_shows_summary_stats_for_own_expenses(client):
    html = _profile_html(client)

    assert b"Total spent" in html
    assert b"Transactions" in html
    assert b"Top category" in html
    assert "₹5,718".encode() in html
    assert b"Shopping" in html


def test_profile_shows_transaction_table(client):
    html = _profile_html(client)

    assert b"Recent transactions" in html
    assert re.search(rb">\d{2} [A-Z][a-z]{2}<", html)
    assert b"Running shoes" in html
    assert b"Groceries" in html
    assert b'class="profile-category-badge"' in html
    assert b'class="profile-amount-cell">' in html


def test_profile_shows_category_breakdown(client):
    html = _profile_html(client)

    assert b"Spending by category" in html
    assert b'class="profile-breakdown-bar bar-w-45"' in html
    for category in (b"Shopping", b"Bills", b"Food", b"Health"):
        assert category in html


def test_profile_keeps_navbar_logged_in_state(client):
    html = _profile_html(client)

    assert b"Hi," in html
    assert b"Sign out" in html


def test_profile_links_its_stylesheet(client):
    html = _profile_html(client)

    assert b"css/profile.css" in html


def test_profile_renders_indian_rupee_amounts(client):
    html = _profile_html(client)

    assert "₹1,250".encode() in html
    assert b"$" not in html
    assert b"USD" not in html
    assert b"password_hash" not in html


def test_profile_groups_lakh_amounts_the_indian_way(client):
    _insert_expense(_user_id(DEMO_EMAIL), 125000, category="Bills")

    html = _profile_html(client)

    assert "₹1,25,000".encode() in html
    assert b"125,000.00" not in html


def test_profile_markup_has_no_inline_styles(client):
    html = _profile_html(client)

    assert b'style="' not in html


def test_profile_amount_header_uses_rupee_label(client):
    html = _profile_html(client)

    assert "Amount (₹)".encode() in html
    assert b"Amount ($)" not in html


def test_profile_css_follows_design_system(app):
    css_path = Path(app.root_path) / "static" / "css" / "profile.css"
    css = css_path.read_text(encoding="utf-8")

    assert "tbody tr:hover" in css
    assert "nth-child(even)" not in css
    assert "0.72rem" not in css
    assert "999px" in css
    assert "th.profile-amount-cell" in css


def test_profile_css_uses_variables_only(app):
    css_path = Path(app.root_path) / "static" / "css" / "profile.css"
    css = css_path.read_text(encoding="utf-8")

    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css)
    assert "var(--accent)" in css


def test_profile_empty_state_for_new_account(client):
    _register(client)
    _login(client, email="asha@example.com", password="secret123")

    html = client.get("/profile").data

    assert b"No expenses yet." in html
    assert "₹0".encode() in html
    assert b'class="profile-table"' not in html
    assert b"Spending by category" not in html


def test_profile_date_range_filtering(client):
    uid = _user_id(DEMO_EMAIL)
    # Insert expense with specific date
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            (uid, 5000, "Travel", "2026-06-15", "Summer trip"),
        )
        conn.commit()
    finally:
        conn.close()

    _login(client)

    # Filter for June 2026 trip only
    response = client.get("/profile?start_date=2026-06-01&end_date=2026-06-30")
    html = response.data

    assert b"Summer trip" in response.data
    assert "₹5,000".encode() in html
    # Demo seed expenses (e.g. Running shoes ₹1,250) should not appear in June filter
    assert b"Running shoes" not in html

    # Filter for non-matching range
    response_empty = client.get("/profile?start_date=2020-01-01&end_date=2020-01-31")
    assert b"Summer trip" not in response_empty.data
    assert b"No expenses yet." in response_empty.data
    assert b'name="start_date" value="2020-01-01"' in response_empty.data
    assert b'name="end_date" value="2020-01-31"' in response_empty.data



def test_profile_deleted_user_session_redirects_to_login(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 9999
        sess["user_name"] = "Ghost"

    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_profile_only_shows_expenses_of_current_user(client):
    _register(client)
    _insert_expense(_user_id("asha@example.com"), 999999, description="She bought a car")

    html = _profile_html(client)

    assert b"She bought a car" not in html
    assert "₹999,999".encode() not in html
    assert "₹5,718".encode() in html


def test_profile_renders_placeholder_for_missing_description(client):
    _insert_expense(_user_id(DEMO_EMAIL), 300, category="Other", description=None)

    html = _profile_html(client)

    assert b">None<" not in html
    assert "₹300".encode() in html


def test_profile_does_not_touch_database(client):
    before = _table_counts()

    _login(client)
    client.get("/profile")

    assert _table_counts() == before
