"""
KayaSparsha — Multi-Agent Pipeline Database
Shared SQLite state store used by all agents in the orchestrator pipeline.

Tables:
  pipeline_run    — one record per orchestrator execution
  research_brief  — output from ResearchAgent
  content_item    — output from ContentAgent (one row per platform)
  media_item      — output from MediaAgent (images + videos)
  published_post  — output from PublisherAgent (live post IDs)
  agent_log       — structured log stream for dashboard display
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import config

# Stored alongside the analytics DB
DB_PATH = Path(config.ANALYTICS_DB_PATH).parent / 'pipeline.db'


# ── Connection helper ─────────────────────────────────────────────────────────

def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(str(DB_PATH), timeout=15)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')   # safe for multi-thread writes
    return c


# ── Schema ────────────────────────────────────────────────────────────────────

def init_db():
    """Create all tables if they don't exist. Safe to call many times."""
    with _conn() as c:
        c.executescript("""
            CREATE TABLE IF NOT EXISTS pipeline_run (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at   TEXT DEFAULT (datetime('now')),
                finished_at  TEXT,
                status       TEXT DEFAULT 'running',
                trigger      TEXT DEFAULT 'manual',
                topic_hint   TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS research_brief (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id        INTEGER REFERENCES pipeline_run(id) ON DELETE CASCADE,
                topic         TEXT NOT NULL,
                summary       TEXT,
                key_points    TEXT DEFAULT '[]',
                sources       TEXT DEFAULT '[]',
                trending_tags TEXT DEFAULT '[]',
                season_tip    TEXT DEFAULT '',
                target_audience TEXT DEFAULT '',
                content_angle TEXT DEFAULT '',
                created_at    TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS content_item (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id     INTEGER REFERENCES pipeline_run(id) ON DELETE CASCADE,
                brief_id   INTEGER REFERENCES research_brief(id),
                platform   TEXT NOT NULL,
                caption    TEXT,
                hashtags   TEXT DEFAULT '',
                cta        TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS media_item (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id      INTEGER REFERENCES pipeline_run(id) ON DELETE CASCADE,
                content_id  INTEGER REFERENCES content_item(id),
                media_type  TEXT NOT NULL,
                local_path  TEXT DEFAULT '',
                hosted_url  TEXT DEFAULT '',
                created_at  TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS published_post (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id       INTEGER REFERENCES pipeline_run(id) ON DELETE CASCADE,
                platform     TEXT NOT NULL,
                post_id      TEXT DEFAULT '',
                post_url     TEXT DEFAULT '',
                caption      TEXT DEFAULT '',
                media_url    TEXT DEFAULT '',
                published_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS agent_log (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id     INTEGER,
                agent      TEXT NOT NULL,
                level      TEXT DEFAULT 'info',
                message    TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
        """)


# ── Pipeline run ──────────────────────────────────────────────────────────────

def start_run(trigger: str = 'manual', topic_hint: str = '') -> int:
    """Create a new pipeline run. Returns its integer ID."""
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO pipeline_run (trigger, topic_hint) VALUES (?,?)",
            (trigger, topic_hint)
        )
        return cur.lastrowid


def finish_run(run_id: int, status: str = 'done'):
    with _conn() as c:
        c.execute(
            "UPDATE pipeline_run SET status=?, finished_at=datetime('now') WHERE id=?",
            (status, run_id)
        )


def get_run(run_id: int) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM pipeline_run WHERE id=?", (run_id,)).fetchone()
    return dict(row) if row else None


def get_recent_runs(limit: int = 15) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM pipeline_run ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Research ──────────────────────────────────────────────────────────────────

def save_research(run_id: int, data: dict) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO research_brief
               (run_id, topic, summary, key_points, sources, trending_tags,
                season_tip, target_audience, content_angle)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                run_id,
                data.get('topic', ''),
                data.get('summary', ''),
                json.dumps(data.get('key_points', []), ensure_ascii=False),
                json.dumps(data.get('sources', []), ensure_ascii=False),
                json.dumps(data.get('trending_tags', []), ensure_ascii=False),
                data.get('season_tip', ''),
                data.get('target_audience', ''),
                data.get('content_angle', ''),
            )
        )
        return cur.lastrowid


def get_research(run_id: int) -> dict | None:
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM research_brief WHERE run_id=? ORDER BY id DESC LIMIT 1",
            (run_id,)
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    for field in ('key_points', 'sources', 'trending_tags'):
        try:
            d[field] = json.loads(d.get(field) or '[]')
        except (json.JSONDecodeError, TypeError):
            d[field] = []
    return d


# ── Content ───────────────────────────────────────────────────────────────────

def save_content(run_id: int, brief_id: int, items: list[dict]) -> list[int]:
    ids: list[int] = []
    with _conn() as c:
        for item in items:
            cur = c.execute(
                """INSERT INTO content_item
                   (run_id, brief_id, platform, caption, hashtags, cta)
                   VALUES (?,?,?,?,?,?)""",
                (
                    run_id, brief_id,
                    item.get('platform', ''),
                    item.get('caption', ''),
                    item.get('hashtags', ''),
                    item.get('cta', ''),
                )
            )
            ids.append(cur.lastrowid)
    return ids


def get_content(run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM content_item WHERE run_id=?", (run_id,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Media ─────────────────────────────────────────────────────────────────────

def save_media(
    run_id: int,
    content_id: int,
    media_type: str,
    local_path: str,
    hosted_url: str,
) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO media_item (run_id, content_id, media_type, local_path, hosted_url)
               VALUES (?,?,?,?,?)""",
            (run_id, content_id, media_type, local_path, hosted_url)
        )
        return cur.lastrowid


def get_media(run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM media_item WHERE run_id=?", (run_id,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Published posts ───────────────────────────────────────────────────────────

def save_published_post(
    run_id: int,
    platform: str,
    post_id: str = '',
    caption: str = '',
    media_url: str = '',
    post_url: str = '',
):
    with _conn() as c:
        c.execute(
            """INSERT INTO published_post
               (run_id, platform, post_id, caption, media_url, post_url)
               VALUES (?,?,?,?,?,?)""",
            (run_id, platform, post_id, caption[:500], media_url, post_url)
        )


def get_recent_posts(limit: int = 20) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM published_post ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Agent log ─────────────────────────────────────────────────────────────────

def log_agent(run_id: int | None, agent: str, message: str, level: str = 'info'):
    """Thread-safe structured log insert + console echo."""
    ts = datetime.now().strftime('%H:%M:%S')
    print(f'[{ts}] [{agent.upper():<12}] {message}', flush=True)
    with _conn() as c:
        c.execute(
            "INSERT INTO agent_log (run_id, agent, level, message) VALUES (?,?,?,?)",
            (run_id, agent, level, message)
        )


def get_recent_logs(run_id: int | None = None, limit: int = 60) -> list[dict]:
    with _conn() as c:
        if run_id is not None:
            rows = c.execute(
                "SELECT * FROM agent_log WHERE run_id=? ORDER BY id DESC LIMIT ?",
                (run_id, limit)
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM agent_log ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
    return [dict(r) for r in rows]


# ── Initialise on first import ────────────────────────────────────────────────
init_db()
