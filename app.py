from flask import Flask, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from database.db import (
    DuplicateEmailError,
    create_user,
    get_db,
    get_user_by_email,
    init_db,
    seed_db,
)

app = Flask(__name__)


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


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    return "Logout — coming in Step 3"


@app.route("/profile")
def profile():
    return "Profile page — coming in Step 4"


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
