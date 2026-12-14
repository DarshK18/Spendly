---
# Spec: Registration

## Overview
Turn the existing `GET /register` page into a working account-creation flow. This is the app's first write path: the registration form submits to a `POST /register` handler that validates the input, hashes the password with werkzeug, and inserts a new row into the `users` table. It gives people real accounts so the later steps (login, logout, profile, expenses) have an identity to work with.

## Depends on
- Step 1 (database setup) — `users` table plus `get_db()`, `init_db()` and `seed_db()` must exist in `database/db.py`.

## Routes
- `GET /register` — render the registration form — public (already implemented)
- `POST /register` — validate the form, create the user, redirect on success — public (new)

## Database changes
No schema changes. The existing `users` table (`id`, `name`, `email` UNIQUE, `password_hash`, `created_at`) already supports this feature.

Add two query helpers in `database/db.py`:
- `get_user_by_email(email)` → returns the matching row or `None`
- `create_user(name, email, password_hash)` → inserts the user and returns the new id

## Templates
- **Create:** none
- **Modify:** `templates/register.html`
  - Replace the hardcoded form action `/register` with `{{ url_for('register') }}`
  - Keep the existing `{% if error %}` block for server-side messages
  - Re-populate the name and email inputs after a failed submit (`value="{{ name }}"`, `value="{{ email }}"`)
  - Add `minlength="8"` to the password input to mirror server-side validation

## Files to change
- `app.py` — accept `POST` on the register route and handle the submission
- `database/db.py` — add `get_user_by_email()` and `create_user()`
- `templates/register.html` — `url_for()` form action, sticky fields, password `minlength`

## Files to create
- None

## New dependencies
No new dependencies (`werkzeug.security` is already installed).

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`generate_password_hash`) — never store, print or log the plain text
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Keep all SQL in `database/db.py`; route functions must not open connections
- Use `url_for()` for every internal link and form action
- Validate on the server: name and email required, password at least 8 characters
- Normalise the email (strip whitespace, lowercase) before lookup and insert
- Duplicate email → re-render the form with a friendly error (handle the UNIQUE constraint)
- On success redirect to `/login` (Post/Redirect/Get), do not render the login page directly
- Use `abort()` only for HTTP-level errors; form errors re-render the page with a message

## Definition of done
- [ ] `GET /register` still renders the form
- [ ] Submitting valid data creates a `users` row with a hashed password (inspect the DB: `password_hash` is not the plain password)
- [ ] After a successful submit the browser lands on `/login`
- [ ] Submitting an already-registered email re-renders the form with an error and creates no second row
- [ ] Submitting a missing name/email or a password shorter than 8 characters re-renders the form with an error
- [ ] Name and email survive a failed submit
- [ ] The seeded demo user is untouched
- [ ] App starts without errors and no template contains a hardcoded internal URL
