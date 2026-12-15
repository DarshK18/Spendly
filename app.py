import os

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import (
    DuplicateEmailError,
    create_user,
    get_db,
    get_user_by_email,
    init_db,
    seed_db,
)

app = Flask(__name__)

# Sessions sign the auth cookie. Set SECRET_KEY in the environment for real
# deployments; this fallback is for local development and tests only.
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")


# ------------------------------------------------------------------ #
# Profile demo data                                                   #
# ------------------------------------------------------------------ #

# Step 4 renders hardcoded data so the profile layout can be reviewed before
# Step 5 wires it to `database/db.py`. Amounts are pre-formatted in INR so no
# template filter is needed yet. Figures mirror the seeded demo expenses.
PROFILE_DEMO_USER = {
    "initials": "DU",
    "name": "Demo User",
    "email": "demo@spendly.com",
    "member_since": "December 2026",
}

PROFILE_DEMO_STATS = (
    {"label": "Total spent", "value": "₹5,718", "hint": "All time"},
    {"label": "This month", "value": "₹5,718", "hint": "December"},
    {"label": "Transactions", "value": "8", "hint": "Recorded"},
    {"label": "Top category", "value": "Shopping", "hint": "₹2,499"},
)

PROFILE_DEMO_TRANSACTIONS = (
    {
        "date": "12 Dec",
        "description": "Running shoes",
        "category": "Shopping",
        "amount": "₹2,499",
    },
    {
        "date": "10 Dec",
        "description": "Electricity bill",
        "category": "Bills",
        "amount": "₹1,250",
    },
    {
        "date": "08 Dec",
        "description": "Lunch with colleagues",
        "category": "Food",
        "amount": "₹450",
    },
    {
        "date": "05 Dec",
        "description": "Pharmacy",
        "category": "Health",
        "amount": "₹600",
    },
    {
        "date": "02 Dec",
        "description": "Metro card top-up",
        "category": "Transport",
        "amount": "₹120",
    },
)

PROFILE_DEMO_BREAKDOWN = (
    {"category": "Shopping", "amount": "₹2,499", "width_class": "bar-w-45"},
    {"category": "Bills", "amount": "₹1,250", "width_class": "bar-w-20"},
    {"category": "Food", "amount": "₹700", "width_class": "bar-w-10"},
    {"category": "Health", "amount": "₹600", "width_class": "bar-w-10"},
    {"category": "Entertainment", "amount": "₹399", "width_class": "bar-w-5"},
    {"category": "Other", "amount": "₹150", "width_class": "bar-w-5"},
    {"category": "Transport", "amount": "₹120", "width_class": "bar-w-5"},
)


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
                return redirect(url_for("landing"))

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
    if not session.get("user_id"):
        return redirect(url_for("login"))

    return render_template(
        "profile.html",
        user=PROFILE_DEMO_USER,
        stats=PROFILE_DEMO_STATS,
        transactions=PROFILE_DEMO_TRANSACTIONS,
        breakdown=PROFILE_DEMO_BREAKDOWN,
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
