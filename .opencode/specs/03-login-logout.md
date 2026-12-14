---
# Spec: Login and Logout

## Overview
Turn the existing `GET /login` page into a working sign-in flow and replace the `GET /logout` placeholder with a real sign-out. Registration already creates accounts with werkzeug-hashed passwords, but until now there is no way to prove who you are. This step adds a `POST /login` handler that verifies the email/password pair with `check_password_hash()`, stores the authenticated user in Flask's signed session cookie, and a `/logout` route that clears it. It is the identity layer every later step (profile, expenses, per-user totals) depends on.

## Depends on
- Step 1 (database setup) — `users` table, `get_db()`, `init_db()`, `seed_db()`.
- Step 2 (registration) — `get_user_by_email()` and `create_user()` exist, and the seeded demo user (`demo@spendly.com` / `demo123`) has a valid password hash.

## Routes
- `GET /login` — render the sign-in form, redirect to `/` if already signed in — public (already implemented)
- `POST /login` — validate credentials, start the session, redirect on success — public (new)
- `GET /logout` — clear the session and redirect to the landing page — logged-in (replaces the Step 3 stub)

`GET /register` and `POST /register` also redirect already-signed-in users to `/`; the register/account no longer appears as an option once authenticated.

No other routes change. `/profile` stays a stub until Step 4.

## Database changes
No schema changes and no new query helpers. `get_user_by_email(email)` in `database/db.py` already returns the `users` row (including `password_hash`) case-insensitively, which is all login needs. Logout touches no database rows.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html`
    - Replace the hardcoded `action="/login"` with `{{ url_for('login') }}`
    - Keep the existing `{% if error %}` block
    - Re-populate the email input after a failed submit: `value="{{ email }}"`
    - Add `autocomplete="email"` to the email input and `autocomplete="current-password"` to the password input
    - Never echo the password back into the form
  - `templates/base.html`
    - In `.nav-links`, branch on `session.get('user_id')`:
      - logged out → "Sign in" (`url_for('login')`) and "Get started" (`url_for('register')`, `nav-cta`) as today
      - logged in → a greeting with `session.get('user_name')` and a "Sign out" link (`url_for('logout')`, `nav-cta`)
    - Keep all links generated with `url_for()`
  - `templates/landing.html`
    - Hide the hero "Create free account" button and the bottom CTA section when `session.get('user_id')` is set
    - Keep the "See how it works" button available in both states

## Files to change
- `app.py` — add `os`/`session` imports, set `app.secret_key`, accept `POST` on `/login`, guard `/login` and `/register` for signed-in users, implement `/logout`
- `templates/login.html` — `url_for()` action, sticky email, autocomplete hints
- `templates/base.html` — logged-in vs logged-out nav links
- `templates/landing.html` — hide signup CTAs when signed in
- `AGENTS.md` — update the route status table (`POST /login` implemented, `GET /logout` implemented)

## Files to create
- `tests/test_login.py` — tests for successful login, bad password, unknown email, missing fields, sticky email, nav state, logout, and signed-in redirects/CTA hiding

## New dependencies
No new dependencies. `flask.session` and `werkzeug.security.check_password_hash` ship with the already-pinned Flask/Werkzeug.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug — verify with `check_password_hash()`, never compare plain text
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Keep all SQL in `database/db.py`; route functions must not open connections
- Use `url_for()` for every internal link and form action
- `app.secret_key` is required before `session` can be used: read `SECRET_KEY` from the environment with a clearly-labelled development fallback. Do not hardcode a production secret and do not add a dependency for it
- Login failure must show one generic message ("Invalid email or password.") so the form never reveals whether an email exists
- On success call `session.clear()` before writing `session["user_id"] = user["id"]` and `session["user_name"] = user["name"]` (prevents session fixation)
- On success redirect with Post/Redirect/Get to `url_for("landing")` — `/profile` is still a stub, so do not redirect there
- Do not implement a `?next=` redirect parameter in this step (avoids open-redirect handling)
- Visiting `/login` or `/register` while signed in must redirect to `url_for("landing")` — do not render the auth pages or allow a second account
- Logout is a `GET` route per `AGENTS.md`; it calls `session.clear()` and redirects to `url_for("landing")`
- Form errors re-render the page with HTTP 400 and a message in the existing `error` variable; reserve `abort()` for HTTP-level errors
- Validate on the server: email and password are required
- Do not modify `database/db.py`, `templates/register.html`, or any stub route outside this step

## Definition of done
- [ ] `GET /login` renders the form and the form posts to `/login` via `url_for('login')`
- [ ] Signing in as `demo@spendly.com` / `demo123` redirects to `/` and the response sets a session cookie
- [ ] After sign-in the navbar shows the user's name and a "Sign out" link instead of "Sign in" / "Get started"
- [ ] Signing in with a wrong password re-renders the form with "Invalid email or password." and does not log the user in
- [ ] Signing in with an unknown email shows the same generic message (no account enumeration)
- [ ] Submitting an empty email or password re-renders the form with an error and creates no session
- [ ] After a failed sign-in the email field is still filled and the password field is empty
- [ ] A freshly registered account can sign in with the password it was created with
- [ ] Clicking "Sign out" hits `/logout`, clears the session, redirects to `/`, and the navbar reverts to "Sign in" / "Get started"
- [ ] Visiting `/logout` while logged out does not error; it just redirects to `/`
- [ ] Visiting `/login` or `/register` while signed in redirects to `/` instead of showing the auth page
- [ ] A signed-in user cannot create a second account through `/register`
- [ ] The landing page hides its "Create free account" CTAs while signed in
- [ ] The seeded demo user and expense rows are unchanged (login writes nothing to the database)
- [ ] `pytest` passes, including the new `tests/test_login.py`
- [ ] Every link and form action added or changed in this step uses `url_for()`; no CSS hex values are added (the pre-existing hardcoded footer links in `base.html` are out of scope for this step)
- [ ] App still starts with `python app.py` on port 5001 without errors
