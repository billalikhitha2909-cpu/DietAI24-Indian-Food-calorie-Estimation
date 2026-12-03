import sqlite3

from fastapi import Request

from backend.app.core.config import DATABASE_PATH


def get_connection():
    conn = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def get_db(request: Request):
    conn = get_connection()

    try:
        yield conn
    finally:
        conn.close()