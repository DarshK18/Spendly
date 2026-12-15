import re
from datetime import date
from database.db import get_db

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"


def _login(client, email=DEMO_EMAIL, password=DEMO_PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def _register(client, name="Test User", email="test@example.com", password="password123"):
    return client.post("/register", data={"name": name, "email": email, "password": password})


def _insert_expense(user_id, amount, category="Food", expense_date=None, description="Test expense"):
    if expense_date is None:
        expense_date = date.today().isoformat()
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, expense_date, description),
        )
        conn.commit()
    finally:
        conn.close()


def _user_id(email):
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def test_date_filter_happy_path(client):
    """Test that GET /profile with start_date and end_date filters expenses and summaries correctly."""
    uid = _user_id(DEMO_EMAIL)
    # Insert specific expenses with known dates
    _insert_expense(uid, 1000, category="Food", expense_date="2026-05-10", description="May Dinner")
    _insert_expense(uid, 2000, category="Travel", expense_date="2026-06-15", description="June Flight")
    _insert_expense(uid, 3000, category="Bills", expense_date="2026-07-20", description="July Rent")

    _login(client)

    # Filter for June only
    response = client.get("/profile?start_date=2026-06-01&end_date=2026-06-30")
    assert response.status_code == 200
    html = response.data

    assert b"June Flight" in html
    assert b"May Dinner" not in html
    assert b"July Rent" not in html
    assert "₹2,000".encode() in html


def test_date_filter_boundary_inclusive(client):
    """Test that date filters are inclusive of start_date and end_date."""
    uid = _user_id(DEMO_EMAIL)
    _insert_expense(uid, 500, category="Food", expense_date="2026-06-01", description="Day One")
    _insert_expense(uid, 600, category="Food", expense_date="2026-06-15", description="Mid Month")
    _insert_expense(uid, 700, category="Food", expense_date="2026-06-30", description="Day Last")

    _login(client)

    response = client.get("/profile?start_date=2026-06-01&end_date=2026-06-30")
    html = response.data

    assert b"Day One" in html
    assert b"Mid Month" in html
    assert b"Day Last" in html


def test_date_filter_only_start_date(client):
    """Test filtering with only start_date provided."""
    uid = _user_id(DEMO_EMAIL)
    _insert_expense(uid, 1500, category="Food", expense_date="2026-04-10", description="Old Expense")
    _insert_expense(uid, 2500, category="Food", expense_date="2026-06-15", description="Recent Expense")

    _login(client)

    response = client.get("/profile?start_date=2026-05-01")
    assert response.status_code == 200
    html = response.data

    assert b"Recent Expense" in html
    assert b"Old Expense" not in html


def test_date_filter_only_end_date(client):
    """Test filtering with only end_date provided."""
    uid = _user_id(DEMO_EMAIL)
    _insert_expense(uid, 1500, category="Food", expense_date="2026-04-10", description="Old Expense")
    _insert_expense(uid, 2500, category="Food", expense_date="2026-06-15", description="Recent Expense")

    _login(client)

    response = client.get("/profile?end_date=2026-05-01")
    assert response.status_code == 200
    html = response.data

    assert b"Old Expense" in html
    assert b"Recent Expense" not in html


def test_date_filter_preserves_inputs_in_form(client):
    """Test that submitted start_date and end_date values are retained in form inputs."""
    _login(client)

    response = client.get("/profile?start_date=2026-03-01&end_date=2026-03-31")
    html = response.data

    assert b'name="start_date"' in html
    assert b'value="2026-03-01"' in html
    assert b'name="end_date"' in html
    assert b'value="2026-03-31"' in html


def test_date_filter_auth_guard(client):
    """Test that unauthenticated visitors are redirected to login even with date parameters."""
    response = client.get("/profile?start_date=2026-01-01&end_date=2026-01-31")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_date_filter_invalid_format_graceful(client):
    """Test that malformed date query parameters do not cause 500 errors."""
    _login(client)

    response = client.get("/profile?start_date=not-a-date&end_date=2026-13-99")
    assert response.status_code in (200, 400)
