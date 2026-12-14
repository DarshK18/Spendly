# Conversation Export

**Project:** `expense-tracker` (Spendly)
**Exported:** 2026-12-14
**Directory:** `C:\Users\darsh\Desktop\Cluade Code\expense-tracker\expense-tracker`

---

## User

> what is this project all about

## Assistant

**Spendly** is a personal expense-tracker web app built with **Flask + SQLite**, and it's currently a *skeleton/tutorial starter project* — most of the functionality is intentionally left for a student to implement.

### What it is

A "track every rupee" personal finance tool. The landing page advertises:

- Logging expenses instantly (category, amount, date, description)
- Understanding spending patterns via category breakdowns and monthly summaries
- Filtering spending by a date range

### Current state

| Part | Status |
|---|---|
| `app.py` | Only `landing`, `register`, `login` GET routes render templates. `logout`, `profile`, `expenses/add`, `expenses/<id>/edit`, `expenses/<id>/delete` are placeholders returning "coming in Step N" strings. |
| `database/db.py` | **Empty stub** — just comments telling the student to write `get_db()`, `init_db()`, `seed_db()` for SQLite (Step 1). |
| `templates/` | `base.html`, `landing.html`, `login.html`, `register.html` are fully designed, but the auth forms POST to `/register` and `/login` — endpoints that **don't exist yet** (no POST handlers). |
| `static/css/style.css` | Complete styling (DM Serif Display / DM Sans, green-ish hero, mock bar chart). |
| `static/js/main.js` | Empty stub. |
| `venv/` | A checked-in virtual environment commit (plus no `README`/`CLAUDE.md`). |

`requirements.txt` pins Flask 3.1.3, Werkzeug 3.1.6, pytest 8.3.5, and pytest-flask 1.3.0 — so the target is a test-driven Flask app run on port **5001**.

### Essentially

It's a **guided course project**: the UI and routes scaffolding exist, but you (the student) are expected to progressively build the database layer, real registration/login with password hashing, sessions, profile, and full CRUD for expenses — the code comments literally reference "Step 1" through "Step 9". Right now, running it gives you a polished static marketing site, not a working app.

---

## User

> /export file.md
