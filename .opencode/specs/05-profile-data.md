# Spec: Profile Data

## Overview
Step 4 shipped the profile page with hardcoded demo data, so every signed-in account saw "Demo User". This step replaces that with real data for the session's `user_id`, adds the missing `get_user_by_id()` lookup, computes the summary/breakdown/recent rows from the `expenses` table, formats amounts as INR with Indian digit grouping via a Jinja `inr` filter, and sends the user to `/profile` immediately after sign-in instead of back to the landing page.

## Depends on
- Step 1 (database setup) — `users` and `expenses` tables and `get_db()`.
- Step 2 (registration) — accounts have `name`, `email`, `created_at`.
- Step 3 (login/logout) — `session["user_id"]` identifies the viewer.
- Step 4 (profile page) — `templates/profile.html`, `static/css/profile.css`, guarded `/profile` route.

## Routes
- `GET /profile` — unchanged path; now renders the signed-in user's real data. Anonymous visitors still redirect to `/login`; a session pointing at a deleted user clears the session and redirects — logged-in.
- `POST /login` — unchanged behaviour except success now redirects to `/profile` — public.

No new routes.

## Database changes
No schema changes. Four read helpers added to `database/db.py`:

| Helper | Query |
|---|---|
| `get_user_by_id(user_id)` | `SELECT * FROM users WHERE id = ?` |
| `get_expense_summary(user_id)` | total + count, this-month total (`substr(date, 1, 7)`), top category + its total |
| `get_category_totals(user_id)` | `SUM(amount)` grouped by category, descending |
| `get_recent_expenses(user_id, limit=5)` | latest rows by `date DESC, id DESC` |

Zero rows must yield zeroed totals and empty lists, never an exception.

## Templates
- **Create:** none
- **Modify:** `templates/profile.html`
  - stat values use `{{ stat.value|inr }}` when `stat.money`
  - transaction amounts and breakdown amounts use the same filter
  - identity card renders `user.initials`, `user.name`, `user.email`, `user.member_since` from the route
  - `{% if transactions %}` guards both panels; otherwise a centered `.profile-empty` card reads "No expenses yet."
  - empty-state styles added to `static/css/profile.css` (variables only)

## Files to change
- `app.py` — drop `PROFILE_DEMO_*`, add `_format_inr`, `_initials`, `_member_since`, `_short_date`, `_bar_width_class`, register the `inr` filter, rewrite `profile()`, redirect login success to `/profile`
- `database/db.py` — the four helpers above
- `templates/profile.html` — filter usage and empty state
- `static/css/profile.css` — `.profile-empty*` rules
- `tests/test_login.py` — login redirect assertion
- `tests/test_profile.py` — real-data assertions plus new coverage
- `AGENTS.md` — `POST /login` row now says it redirects to `/profile`

## Files to create
- none

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- All SQL lives in `database/db.py`; the route only calls helpers and builds the view model
- Never render `password_hash`; pass only name, email and member-since to the template
- Format money with the `inr` filter — `₹` plus Indian grouping, no `.00` for whole amounts
- Keep bar widths as `bar-w-*` classes; no inline styles
- Do not implement or link to `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete`

## Definition of done
- [ ] `POST /login` with valid credentials redirects to `/profile`
- [ ] The profile page shows the signed-in user's name, email and initials — never another account's
- [ ] Total spent, this month, transaction count and top category match that user's rows
- [ ] A brand-new account sees `₹0` stats and the "No expenses yet." empty state
- [ ] A ₹1,25,000 expense renders as `₹1,25,000`, not `₹125,000` or `125,000.00`
- [ ] Expenses belonging to another user never appear, and do not change the totals
- [ ] A session pointing at a deleted user redirects to `/login` with the session cleared
- [ ] `pytest` passes, including the updated login and profile suites
