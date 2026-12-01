import uuid

from psycopg.errors import UniqueViolation

from app.sessions.db import pool


def create_user(email, name, password_hash):
    user_id = str(uuid.uuid4())
    try:
        with pool.connection() as conn:
            conn.execute(
                "INSERT INTO users (user_id, email, name, password_hash) VALUES (%s, %s, %s, %s)",
                (user_id, email, name, password_hash),
            )
    except UniqueViolation:
        return None          # email already registered
    return user_id


def get_by_email(email):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT user_id, email, name, password_hash, is_active FROM users WHERE email = %s",
            (email,),
        ).fetchone()


def get_by_id(user_id):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT user_id, email, name, password_hash, is_active FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()