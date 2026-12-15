import re
from pathlib import Path

from database.db import get_db


def _login(client, **overrides):
    data = {
        "email": "demo@spendly.com",
        "password": "demo123",
    }
    data.update(overrides)
    return client.post("/login", data=data)


def _table_counts():
    conn = get_db()
    try:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        expenses = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        return users, expenses
    finally:
        conn.close()


def _profile_html(client):
    _login(client)
    return client.get("/profile").data


def test_profile_redirects_anonymous_visitor(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_renders_for_logged_in_user(client):
    response = _login(client)
    assert response.status_code == 302

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Your profile" in response.data


def test_profile_shows_identity_card(client):
    html = _profile_html(client)

    assert b"Demo User" in html
    assert b"demo@spendly.com" in html
    assert b"Member since" in html
    assert b"December 2026" in html
    assert b'class="profile-avatar"' in html


def test_profile_shows_summary_stats(client):
    html = _profile_html(client)

    assert b"Total spent" in html
    assert b"Transactions" in html
    assert b"Top category" in html
    assert "₹5,718".encode() in html


def test_profile_shows_transaction_table(client):
    html = _profile_html(client)

    assert b"Recent transactions" in html
    assert html.count(b"<tr") >= 4
    assert b"Running shoes" in html
    assert b"Electricity bill" in html
    assert b'class="profile-category-badge"' in html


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


def test_profile_does_not_touch_database(client):
    before = _table_counts()

    _login(client)
    client.get("/profile")

    assert _table_counts() == before
