# AGENTS.md

## Project

Spendly — a personal expense tracker built with Flask + SQLite. It is a **guided tutorial scaffold**, not a finished app: `app.py` has working GET pages for landing/auth/terms/privacy, while the database layer and most features are intentionally unimplemented.

## Run

`venv/` is gitignored, so a fresh clone must create it:

```powershell
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

- Use `python app.py`, not `flask run`: the app explicitly listens on **port 5001** (`app.run(debug=True, port=5001)`).
- SQLite database file is expected at the repo root as `expense_tracker.db` (gitignored).
- There are no tests, test directory, lint/format config, CI, or migrations yet. `pytest`/`pytest-flask` are installed; add tests elsewhere without assuming a suite exists.

## Current state / gotchas

- `database/db.py` is a stub. Its intended contract is `get_db()`, `init_db()`, `seed_db()`; nothing imports it yet.
- `/logout`, `/profile`, `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete` return placeholder "coming in Step N" strings. Do not mistake these for finished behavior.
- `templates/login.html` and `register.html` POST to `/login` and `/register`, but those endpoints currently only accept GET. Auth is not functional.
- Route endpoint names are referenced by `url_for` in `templates/base.html` (e.g. `landing`, `login`, `register`); renaming a function breaks templates.
- The "See how it works" modal is implemented inline in `landing.html`'s `scripts` block; its placeholder YouTube URL is meant to be replaced.

## Conventions

- All pages extend `templates/base.html`; use its `title`, `head`, `content`, and `scripts` blocks.
- `static/css/style.css` is global. Page-specific CSS goes in a separate file loaded from the `head` block (see `landing.css` in `landing.html`).
- **Vanilla JS only** — no JS frameworks or libraries (project constraint).
- Currency and copy are India-oriented (rupee `₹`, "Track every rupee").
- Commit messages use an area prefix (e.g. `landing: ...`).
- `file.md` and `file.txt` are exported chat/prompt history, not project documentation; don't treat their claims as current (e.g. it wrongly says `venv/` is committed).
