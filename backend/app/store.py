"""Small SQL repository supporting SQLite locally and pooled PostgreSQL deployments."""
import os
import sqlite3
import json
import uuid
import threading
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

DSN = os.getenv("DATABASE_URL", "")
LOCAL = ROOT / "prekaur.sqlite3"

POOL = None
_POOL_LOCK = threading.Lock()


def uid():
    return str(uuid.uuid4())


def now():
    return datetime.now(timezone.utc).isoformat()


def open_pool():
    """Create the PostgreSQL pool once, when the application starts."""
    global POOL

    if not DSN or POOL is not None:
        return

    with _POOL_LOCK:
        if POOL is not None:
            return

        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        pool = ConnectionPool(
            conninfo=DSN,
            min_size=1,
            max_size=5,
            kwargs={"row_factory": dict_row},
            open=False,
        )
        pool.open(wait=True, timeout=10)
        POOL = pool


def close_pool():
    """Close the PostgreSQL pool during application shutdown."""
    global POOL

    with _POOL_LOCK:
        if POOL is not None:
            POOL.close()
            POOL = None


@contextmanager
def connection():
    if DSN and POOL is not None:
        with POOL.connection() as db:
            yield db
        return

    if DSN:
        # Direct-connection fallback for tests and standalone use.
        import psycopg
        from psycopg.rows import dict_row
        db = psycopg.connect(DSN, row_factory=dict_row)
    else:
        db = sqlite3.connect(LOCAL, timeout=30)
        db.row_factory = sqlite3.Row

    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def execute(sql, args=(), fetch=False):
    with connection() as db:
        cur = db.execute(sql.replace("?", "%s") if DSN else sql, args)
        return [dict(r) for r in cur.fetchall()] if fetch else None


SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, display_name TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moderation_results (id TEXT PRIMARY KEY, decision TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY, author_id TEXT NOT NULL REFERENCES profiles(id), caption TEXT NOT NULL, media_url TEXT, media_type TEXT, result_id TEXT NOT NULL REFERENCES moderation_results(id), created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS comments (id TEXT PRIMARY KEY, post_id TEXT NOT NULL REFERENCES posts(id), text TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS likes (post_id TEXT NOT NULL REFERENCES posts(id), profile_id TEXT NOT NULL REFERENCES profiles(id), PRIMARY KEY(post_id, profile_id));
CREATE TABLE IF NOT EXISTS follows (follower_id TEXT NOT NULL REFERENCES profiles(id), followed_id TEXT NOT NULL REFERENCES profiles(id), PRIMARY KEY(follower_id, followed_id));
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, post_id TEXT NOT NULL REFERENCES posts(id), reason TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS appeals (id TEXT PRIMARY KEY, result_id TEXT NOT NULL REFERENCES moderation_results(id), reason TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications (id TEXT PRIMARY KEY, message TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feed_events (id TEXT PRIMARY KEY, post_id TEXT, kind TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feed_resets (id TEXT PRIMARY KEY, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS posts_created ON posts(created_at);
CREATE INDEX IF NOT EXISTS results_created ON moderation_results(created_at);
"""


def init():
    for statement in SCHEMA.split(";"):
        if statement.strip():
            execute(statement)

    if not execute("SELECT id FROM profiles WHERE id=?", ("local",), True):
        execute(
            "INSERT INTO profiles(id,display_name,created_at) VALUES(?,?,?)",
            ("local", "Local member", now()),
        )


def save_result(result):
    result = {**result, "id": uid()}
    execute(
        "INSERT INTO moderation_results(id,decision,payload,created_at) VALUES(?,?,?,?)",
        (result["id"], result["decision"], json.dumps(result), now()),
    )
    return result


def notify(message):
    execute(
        "INSERT INTO notifications(id,message,created_at) VALUES(?,?,?)",
        (uid(), message, now()),
    )
