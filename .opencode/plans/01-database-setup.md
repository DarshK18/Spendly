# Plan — Step 1: Database Setup (Spendly)

Source spec: `.opencode/specs/01-database-setup.md`
Branch: `feature/database-setup`
Status: **plan only — no code written**

---

## 1. Goal

Replace the comment stub in `database/db.py` with a working SQLite data layer
(`get_db()`, `init_db()`, `seed_db()`) and wire startup initialisation into `app.py`
so the DB file and demo data exist before any route is used.

Scope is exactly the spec. No new routes, no auth, no templates changed.

---

## 2. Decisions (locked unless you object)

| # | Decision | Rationale |
|---|---|---|
| D1 | DB filename: **`expense_tracker.db`** in project root | Spec allows either name; `.gitignore` already lists `expense_tracker.db`, so no `.gitignore` edit and the file never gets committed. |
| D2 | DB path resolved from **file location**, not CWD | `BASE_DIR = Path(__file__).resolve().parent.parent` → DB path is correct whether launched as `python app.py`, `flask run`, or from `pytest`. Prevents a stray 2nd DB when CWD differs. |
| D3 | `get_db()` returns a **plain `sqlite3.Connection`** (no Flask `g` caching, no auto-close) | Spec signature says "returns the connection". Callers in later steps own the lifecycle. Keeps Step 1 dependency-free and testable outside app context. |
| D4 | `init_db()` / `seed_db()` run at **import time** of `app.py`, inside `with app.app_context():` | Spec §6 asks for this explicitly. Both functions are idempotent, so the Werkzeug reloader running the module twice is harmless. |
| D5 | Seed dates computed **relative to today, clamped to the current month** | Spec says "dates spread across current month". Clamping to `1..today.day` avoids future-dated expenses. May repeat a day early in the month — acceptable and still "spread". |
| D6 | No `tests/` directory added | Spec §8 "Files to Create: None". pytest + pytest-flask stay pinned but unused this step. Verification is scripted/manual (see §8). |
| D7 | `SECRET_KEY` **not** added to `app.py` | Out of scope for Step 1; needed in Step 3 (auth/session). Flagging so it isn't forgotten. |

Open questions for you: D1 (name) and D6 (tests) are the only ones where the spec leaves a real choice.

---

## 3. Files changed

```
database/db.py    → full implementation (get_db, init_db, seed_db + schema DDL)
app.py            → import the 3 helpers, call init_db()/seed_db() on startup
```

No other files. No new files. No new pip packages (`sqlite3` stdlib + `werkzeug.security`, both already present).

---

## 4. `database/db.py` design

### 4.1 Module constants

```python
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "expense_tracker.db"

CATEGORIES = ["Food", "Transport", "Bills", "Health",
              "Entertainment", "Shopping", "Other"]
```

`CATEGORIES` is exported so later steps (add/edit expense forms) reuse one source of truth instead of re-typing the list.

### 4.2 `get_db()`

```python
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # dict-like access: row["email"]
    conn.execute("PRAGMA foreign_keys = ON")  # per-connection, must be every time
    return conn
```

- `PRAGMA` is applied on **every** connection (AGENTS.md + spec §11 requirement — SQLite defaults it off).
- No `isolation_level` change, no `check_same_thread` override: each request opens/closes its own connection in the same thread, so defaults are correct.

### 4.3 `init_db()`

Two `CREATE TABLE IF NOT EXISTS` statements executed and committed:

```sql
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    amount      REAL    NOT NULL,
    category    TEXT    NOT NULL,
    date        TEXT    NOT NULL,
    description TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
```

- `date` stored as `YYYY-MM-DD` text (spec §11), validated at the app layer in later steps — no CHECK constraint so Step 7 can't be blocked by it.
- `description` nullable per schema table.
- Connection closed in a `finally` (or context manager) so a failed DDL doesn't leak the handle.

### 4.4 `seed_db()`

```
conn = get_db()
try:
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
        return                      # idempotent: never duplicate
    insert demo user (parameterized)
    user_id = cursor.lastrowid
    insert 8 expenses (parameterized, executemany)
    conn.commit()
finally:
    conn.close()
```

Demo user: `Demo User` / `demo@spendly.com` / `demo123`, hashed with
`generate_password_hash("demo123")` (Werkzeug 3.1 default = scrypt). Plaintext password is never stored.

Seed rows (all `user_id` = new demo id, one row per category + a second Food row):

| # | amount (REAL) | category | description |
|---|---|---|---|
| 1 | 450.0 | Food | Lunch with colleagues |
| 2 | 120.0 | Transport | Metro card top-up |
| 3 | 1250.0 | Bills | Electricity bill |
| 4 | 600.0 | Health | Pharmacy |
| 5 | 399.0 | Entertainment | Movie tickets |
| 6 | 2499.0 | Shopping | Running shoes |
| 7 | 150.0 | Other | Stationery |
| 8 | 250.0 | Food | Groceries |

- Amounts are plain floats (no `₹`, no formatting) — symbol is render-time only (AGENTS.md).
- All 7 fixed categories covered by 8 rows, satisfying "at least one expense per category".
- Dates: 8 days evenly spread across `1..today.day` of the current month, `strftime("%Y-%m-%d")`.

---

## 5. `app.py` changes

Top of file:

```python
from database.db import get_db, init_db, seed_db

app = Flask(__name__)

with app.app_context():
    init_db()
    seed_db()
```

- Placed **before** the route definitions so the data layer is ready on first request.
- All 10 existing routes, the placeholder strings, and `app.run(debug=True, port=5001)` stay byte-for-byte unchanged.
- `get_db` is imported to satisfy spec §6 even though Step 1 doesn't call it yet (silences nothing, but keeps the future import line free of churn). Alternative: import only `init_db, seed_db` now — minor, your call.

---

## 6. Risks / edge cases

1. **Stray DB directory** — if `BASE_DIR` were wrong, SQLite would silently create an empty file. Mitigated by D2 and by asserting the file exists in verification.
2. **Double execution under reloader** — `debug=True` runs the module twice; `init_db`/`seed_db` are idempotent, so second run is a no-op.
3. **Import-time side effect** — importing `app` from a future test file will create/seed the DB. Acceptable for this tutorial, but worth remembering when Step 3 adds a test database fixture (that fixture should point `DB_PATH` elsewhere or monkeypatch it).
4. **`AUTOINCREMENT`** — spec says "autoincrement", so it's explicit; harmless here.
5. **Old DB from another name** — none exists (verified), so no migration or conflict.

---

## 7. Out of scope

- Auth routes/handlers, `SECRET_KEY`, `session` usage (Steps 3–4)
- Expense CRUD routes (Steps 7–9)
- Template changes of any kind
- Query helpers beyond the three functions in the spec (`get_user_by_email`, etc. wait for their step)

---

## 8. Verification (run after implementation)

```bash
# 1. fresh start — DB file appears, app boots
rm -f expense_tracker.db
python app.py            # expect: no traceback, serving on :5001

# 2. schema + constraints
python -c "
import sqlite3
c = sqlite3.connect('expense_tracker.db')
print([r[0] for r in c.execute(\"select name from sqlite_master where type='table'\")])
print(c.execute('select count(*) from users').fetchone())
print(c.execute('select count(*) from expenses').fetchone())
print([r[0] for r in c.execute('select distinct category from expenses order by 1')])
print([r[0] for r in c.execute('select date(format) from (select 1 as format)')][:1])
"

# 3. idempotency — run startup twice, counts must stay 1 user / 8 expenses
python -c "from app import app; app.app_context().push(); from database.db import init_db, seed_db; init_db(); seed_db()"

# 4. duplicate email rejected
python -c "
from database.db import get_db
c = get_db()
try:
    c.execute('insert into users (name,email,password_hash) values (?,?,?)', ('X','demo@spendly.com','h'))
    print('FAIL: duplicate accepted')
except Exception as e:
    print('OK:', type(e).__name__)
"

# 5. FK enforcement (must fail on both sides)
python -c "
from database.db import get_db
c = get_db()
try:
    c.execute('insert into expenses (user_id,amount,category,date) values (?,?,?,?)', (99999, 1.0, 'Food', '2026-12-01'))
    print('FAIL: orphan accepted')
except Exception as e:
    print('OK:', type(e).__name__)
"
```

Expected: 1 user, 8 expenses, all 7 categories present, password starts with `scrypt:` (not `demo123`), both negative tests raise `IntegrityError`.

---

## 9. Definition of Done → where it's satisfied

| Spec checkbox | Satisfied by |
|---|---|
| DB file created on startup | `init_db()` via `sqlite3.connect` + startup call |
| Both tables, correct schema/constraints | §4.3 DDL |
| Demo user with hashed password | §4.4 |
| 8 expenses across categories | §4.4 table |
| No duplicate seed data | `COUNT(*)` early return |
| App starts without errors | §5 wiring |
| FK enforcement works | `PRAGMA foreign_keys = ON` in `get_db()` |
| All queries parameterized | every seed insert uses `?` placeholders |
