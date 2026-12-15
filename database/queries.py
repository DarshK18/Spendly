"""Pure query helpers for Spendly profile page data.

No Flask imports — just raw sqlite3 via get_db(). Each function opens its own
connection, runs parameterized queries, and closes the connection before
returning.
"""

from datetime import date, datetime

from database.db import get_db


def get_user_by_id(user_id):
    """Return a dict with name, email, member_since for the given user id.

    member_since is derived from users.created_at and formatted as
    "Month YYYY" (e.g. "January 2026"). Returns None if the user does not
    exist.
    """
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    try:
        member_since = datetime.strptime(
            row["created_at"][:10], "%Y-%m-%d"
        ).strftime("%B %Y")
    except (TypeError, ValueError):
        member_since = "—"

    return {
        "name": row["name"],
        "email": row["email"],
        "member_since": member_since,
    }


def get_summary_stats(user_id, start_date=None, end_date=None):
    """Return spending summary for one user, optionally filtered by date range.

    Keys: total_spent, transaction_count, top_category, month_total, top_total.
    A user with no expenses gets zeroed totals and top_category of "—".
    """
    conn = get_db()
    try:
        where_clause = "WHERE user_id = ?"
        params = [user_id]
        if start_date:
            where_clause += " AND date >= ?"
            params.append(start_date)
        if end_date:
            where_clause += " AND date <= ?"
            params.append(end_date)

        totals = conn.execute(
            f"SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*)"
            f" FROM expenses {where_clause}",
            tuple(params),
        ).fetchone()

        # Month total query respects both user and current month prefix, plus optional filters
        month_params = [user_id, date.today().strftime("%Y-%m")]
        month_where = "WHERE user_id = ? AND substr(date, 1, 7) = ?"
        if start_date:
            month_where += " AND date >= ?"
            month_params.append(start_date)
        if end_date:
            month_where += " AND date <= ?"
            month_params.append(end_date)

        month_total = conn.execute(
            f"SELECT COALESCE(SUM(amount), 0) FROM expenses {month_where}",
            tuple(month_params),
        ).fetchone()[0]

        top = conn.execute(
            f"SELECT category, SUM(amount) AS total FROM expenses"
            f" {where_clause} GROUP BY category"
            f" ORDER BY total DESC, category LIMIT 1",
            tuple(params),
        ).fetchone()
        top_category = top["category"] if top else "—"
        top_total = top["total"] if top else 0
        total = totals["total"]
        count = totals[1]
    finally:
        conn.close()

    return {
        "total_spent": total,
        "transaction_count": count,
        "top_category": top_category,
        "top_total": top_total,
        "month_total": month_total,
    }


def get_recent_transactions(user_id, limit=10, start_date=None, end_date=None):
    """Return the latest expenses for one user, newest first, optionally filtered by date range.

    Each item is a dict with date, description, category, amount.
    Returns an empty list if the user has no matching expenses.
    """
    conn = get_db()
    try:
        where_clause = "WHERE user_id = ?"
        params = [user_id]
        if start_date:
            where_clause += " AND date >= ?"
            params.append(start_date)
        if end_date:
            where_clause += " AND date <= ?"
            params.append(end_date)
        params.append(limit)

        rows = conn.execute(
            f"SELECT date, description, category, amount FROM expenses"
            f" {where_clause} ORDER BY date DESC, id DESC LIMIT ?",
            tuple(params),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "date": row["date"],
            "description": row["description"],
            "category": row["category"],
            "amount": row["amount"],
        }
        for row in rows
    ]


def get_category_breakdown(user_id, start_date=None, end_date=None):
    """Return category spending breakdown for one user, optionally filtered by date range.

    Each item is a dict with name, amount, pct (integer percentage of total,
    rounded to nearest int). pct values sum to 100; the largest category
    absorbs any rounding remainder. Ordered by amount descending.
    Returns an empty list if the user has no matching expenses.
    """
    conn = get_db()
    try:
        where_clause = "WHERE user_id = ?"
        params = [user_id]
        if start_date:
            where_clause += " AND date >= ?"
            params.append(start_date)
        if end_date:
            where_clause += " AND date <= ?"
            params.append(end_date)

        rows = conn.execute(
            f"SELECT category AS name, SUM(amount) AS amount FROM expenses"
            f" {where_clause} GROUP BY category"
            f" ORDER BY amount DESC, name",
            tuple(params),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    total = sum(row["amount"] for row in rows)

    result = [
        {
            "name": row["name"],
            "amount": row["amount"],
            "pct": int(round(row["amount"] / total * 100)) if total > 0 else 0,
        }
        for row in rows
    ]

    # Adjust the largest category to absorb any rounding remainder so pct sums
    # to exactly 100.
    current_sum = sum(item["pct"] for item in result)
    diff = 100 - current_sum
    if diff != 0 and result:
        result[0]["pct"] += diff

    return result
