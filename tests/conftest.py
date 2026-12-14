import pytest

import database.db as db_module


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """Flask app backed by a throwaway SQLite file per test."""
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")

    from app import app as flask_app

    flask_app.config.update(TESTING=True)

    with flask_app.app_context():
        db_module.init_db()
        db_module.seed_db()

    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()
