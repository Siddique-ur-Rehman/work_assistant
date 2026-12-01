import psycopg
from app.config.settings import settings

SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id       TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

with psycopg.connect(settings.app_db_url, autocommit=True) as conn:
    conn.execute(SQL)
    print("users table is ready")