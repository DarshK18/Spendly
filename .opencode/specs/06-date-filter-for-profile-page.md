---
# Spec: Date Filter For Profile Page

## Overview
This feature adds a date filter mechanism to the user profile page, allowing logged-in users to filter their displayed expenses and summary metrics by a specific start date and end date range.

## Depends on
Step 05 (Backend routes for profile page) must be complete.

## Routes
- `GET /profile` — Renders profile page with optional `start_date` and `end_date` query parameters — logged-in

## Database changes
No database changes.

## Templates
- **Create:** None
- **Modify:** `templates/profile.html` (add date filter form inputs/query params)

## Files to change
- `app.py`
- `database/queries.py` (or `database/db.py`)
- `templates/profile.html`
- `tests/test_profile.py`

## Files to create
None

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`

## Definition of done
1. `/profile?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` filters expenses and summaries correctly.
2. Form controls on `profile.html` submit query parameters to `/profile`.
3. All tests pass successfully (`pytest`).
---
