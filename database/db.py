"""SQLite data layer for Spendly.

Every database access goes through this module — route functions must never
open a connection directly. No ORM: plain sqlite3 with parameterized queries.
"""

import sqlite3
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

# Database lives in the project root, resolved from this file so the path is
# correct no matter which directory the app is started from.
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "expense_tracker.db"

# Fixed category list — the single source of truth for the rest of the app.
CATEGORIES = (
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    amount      REAL    NOT NULL,
    category    TEXT    NOT NULL,
    date        TEXT    NOT NULL,
    description TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
"""

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"

# (amount, category, description) — one row per category, Food twice.
DEMO_EXPENSES = (
    (450.0, "Food", "Lunch with colleagues"),
    (120.0, "Transport", "Metro card top-up"),
    (1250.0, "Bills", "Electricity bill"),
    (600.0, "Health", "Pharmacy"),
    (399.0, "Entertainment", "Movie tickets"),
    (2499.0, "Shopping", "Running shoes"),
    (150.0, "Other", "Stationery"),
    (250.0, "Food", "Groceries"),
)


class DuplicateEmailError(Exception):
    """Raised when a registration email already belongs to a user."""


def get_db():
    """Return a SQLite connection with row access by name and FKs enforced."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # SQLite disables foreign keys per connection, so this must run every time.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create both tables if they don't exist. Safe to call repeatedly."""
    conn = get_db()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def _seed_dates(count):
    """Spread `count` YYYY-MM-DD dates across this month, never in the future."""
    today = date.today()
    span = today.day - 1
    return [
        date(today.year, today.month, 1 + round(i * span / (count - 1))).isoformat()
        for i in range(count)
    ]


def seed_db():
    """Insert demo user and sample expenses once. No-op if users already exist."""
    conn = get_db()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return

        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", DEMO_EMAIL, generate_password_hash(DEMO_PASSWORD)),
        )
        user_id = cursor.lastrowid

        rows = [
            (user_id, amount, category, day, description)
            for (amount, category, description), day in zip(
                DEMO_EXPENSES, _seed_dates(len(DEMO_EXPENSES))
            )
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def get_user_by_email(email):
    """Return the user with this email (case-insensitive) or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Return the user with this primary key or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    finally:
        conn.close()


def create_user(name, email, password_hash):
    """Insert a user and return their id. Raises DuplicateEmailError."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email.strip().lower(), password_hash),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        raise DuplicateEmailError(email) from exc
    finally:
        conn.close()


def get_expense_summary(user_id):
    """Return totals for one user's expenses.

    Keys: total, count, month_total, top_category, top_total. A user with no
    expenses gets zeroed totals and ``top_category`` of None.
    """
    conn = get_db()
    try:
        totals = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count"
            " FROM expenses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        month_total = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses"
            " WHERE user_id = ? AND substr(date, 1, 7) = ?",
            (user_id, date.today().strftime("%Y-%m")),
        ).fetchone()[0]
        top = conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses"
            " WHERE user_id = ? GROUP BY category"
            " ORDER BY total DESC, category LIMIT 1",
            (user_id,),
        ).fetchone()
        top_category = top["category"] if top else None
        top_total = top["total"] if top else 0
        total = totals["total"]
        count = totals["count"]
    finally:
        conn.close()

    return {
        "total": total,
        "count": count,
        "month_total": month_total,
        "top_category": top_category,
        "top_total": top_total,
    }


def get_category_totals(user_id):
    """Return (category, total) rows for one user, biggest spend first."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses"
            " WHERE user_id = ? GROUP BY category"
            " ORDER BY total DESC, category",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()


def get_recent_expenses(user_id, limit=5):
    """Return the latest expenses for one user, newest first."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT amount, category, date, description FROM expenses"
            " WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()
