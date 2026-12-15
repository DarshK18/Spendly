import os
from datetime import datetime

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import (
    DuplicateEmailError,
    create_user,
    get_user_by_email,
    init_db,
    seed_db,
)

from database.queries import (
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id as query_get_user_by_id,
)

app = Flask(__name__)

# Sessions sign the auth cookie. Set SECRET_KEY in the environment for real
# deployments; this fallback is for local development and tests only.
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")


# ------------------------------------------------------------------ #
# Presentation helpers                                                #
# ------------------------------------------------------------------ #

def _format_inr(amount):
    """Format a number as rupees with Indian digit grouping (₹1,25,000)."""
    value = float(amount or 0)
    whole, _, decimals = f"{abs(value):.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    grouped = ",".join(groups + [tail])

    if decimals == "00":
        return f"₹{'-' if value < 0 else ''}{grouped}"
    return f"₹{'-' if value < 0 else ''}{grouped}.{decimals}"


def _initials(name):
    """Return one or two uppercase initials for a display name."""
    parts = name.split()
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _member_since(created_at):
    """Turn a SQLite timestamp into 'December 2026'."""
    try:
        return datetime.strptime(created_at[:10], "%Y-%m-%d").strftime("%B %Y")
    except (TypeError, ValueError):
        return "—"


def _short_date(iso_date):
    """Turn '2026-12-12' into '12 Dec'."""
    try:
        return datetime.strptime(iso_date, "%Y-%m-%d").strftime("%d %b")
    except (TypeError, ValueError):
        return iso_date


def _bar_width_class(amount, total):
    """Pick the nearest 5% width class for a category bar."""
    total = float(total or 0)
    if total <= 0:
        return "bar-w-5"

    percent = int(round(float(amount) / total * 100 / 5) * 5)
    percent = max(5, min(100, percent))
    return f"bar-w-{percent}"


app.jinja_env.filters["inr"] = _format_inr


# ------------------------------------------------------------------ #
# Database                                                            #
# ------------------------------------------------------------------ #

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


def _validate_registration(form):
    """Return (data, error) for a registration form submission."""
    name = form.get("name", "").strip()
    email = form.get("email", "").strip()
    password = form.get("password", "")

    if not name:
        return None, "Please enter your full name."

    if not email:
        return None, "Please enter your email address."

    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        return None, "Enter a valid email address."

    if len(password) < 8:
        return None, "Password must be at least 8 characters."

    return {"name": name, "email": email, "password": password}, None


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("landing"))

    if request.method == "POST":
        data, error = _validate_registration(request.form)
        if error is None:
            if get_user_by_email(data["email"]) is not None:
                error = "An account with that email already exists. Try signing in instead."
            else:
                try:
                    create_user(
                        data["name"],
                        data["email"],
                        generate_password_hash(data["password"]),
                    )
                except DuplicateEmailError:
                    error = "An account with that email already exists. Try signing in instead."
                else:
                    return redirect(url_for("login"))

        return render_template(
            "register.html",
            error=error,
            name=request.form.get("name", "").strip(),
            email=request.form.get("email", "").strip(),
        ), 400

    return render_template("register.html", name="", email="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("landing"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            error = "Please enter your email and password."
        else:
            user = get_user_by_email(email)
            if user is None or not check_password_hash(
                user["password_hash"], password
            ):
                error = "Invalid email or password."
            else:
                session.clear()
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                return redirect(url_for("profile"))

        return render_template("login.html", error=error, email=email), 400

    return render_template("login.html", email="")


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    user = query_get_user_by_id(user_id)
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    session["user_name"] = user["name"]

    start_date = request.args.get("start_date", "").strip() or None
    end_date = request.args.get("end_date", "").strip() or None

    summary = get_summary_stats(user_id, start_date=start_date, end_date=end_date)

    top_hint = (
        _format_inr(summary["top_total"])
        if summary["top_category"] and summary["top_category"] != "—"
        else "No spending yet"
    )

    stats = (
        {
            "label": "Total spent",
            "value": summary["total_spent"],
            "money": True,
            "hint": "All time",
        },
        {
            "label": "This month",
            "value": summary["month_total"],
            "money": True,
            "hint": datetime.now().strftime("%B"),
        },
        {
            "label": "Transactions",
            "value": summary["transaction_count"],
            "money": False,
            "hint": "Recorded",
        },
        {
            "label": "Top category",
            "value": summary["top_category"],
            "money": False,
            "hint": top_hint,
        },
    )

    breakdown = [
        {
            "category": row["name"],
            "amount": row["amount"],
            "width_class": _bar_width_class(row["amount"], summary["total_spent"]),
        }
        for row in get_category_breakdown(user_id, start_date=start_date, end_date=end_date)
    ]

    transactions = [
        {**row, "date": _short_date(row["date"])}
        for row in get_recent_transactions(user_id, limit=10, start_date=start_date, end_date=end_date)
    ]

    return render_template(
        "profile.html",
        user={
            "initials": _initials(user["name"]),
            "name": user["name"],
            "email": user["email"],
            "member_since": user["member_since"],
        },
        stats=stats,
        transactions=transactions,
        breakdown=breakdown,
        start_date=start_date or "",
        end_date=end_date or "",
    )


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
