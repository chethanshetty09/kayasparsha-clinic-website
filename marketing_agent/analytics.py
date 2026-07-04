"""
KayaSparsha Marketing Agent — Analytics & Performance Tracking
Tracks posts → leads → bookings → revenue. Feeds back into content strategy.
"""
import sqlite3
import json
from datetime import datetime, timedelta
import config


def get_db():
    conn = sqlite3.connect(config.ANALYTICS_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create analytics tables if they don't exist."""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS posts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            platform        TEXT NOT NULL,       -- instagram / facebook / whatsapp / google
            post_id         TEXT,                -- platform's post ID
            pillar          TEXT,
            treatment       TEXT,
            caption         TEXT,
            image_url       TEXT,
            posted_at       TEXT DEFAULT (datetime('now')),
            impressions     INTEGER DEFAULT 0,
            reach           INTEGER DEFAULT 0,
            saves           INTEGER DEFAULT 0,
            comments        INTEGER DEFAULT 0,
            dms_generated   INTEGER DEFAULT 0,
            leads_generated INTEGER DEFAULT 0,
            bookings        INTEGER DEFAULT 0,
            revenue_inr     REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS leads (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            platform        TEXT,
            source_post_id  TEXT,               -- links to posts.id
            phone           TEXT,
            health_concern  TEXT,
            lead_score      TEXT,               -- hot / warm / cold
            status          TEXT DEFAULT 'new', -- new / contacted / booked / lost
            created_at      TEXT DEFAULT (datetime('now')),
            converted_at    TEXT,
            appointment_id  TEXT,               -- clinic backend appointment ID
            revenue_inr     REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS content_performance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            pillar      TEXT,
            treatment   TEXT,
            avg_reach   REAL DEFAULT 0,
            avg_leads   REAL DEFAULT 0,
            avg_revenue REAL DEFAULT 0,
            sample_size INTEGER DEFAULT 0,
            updated_at  TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()


# ── Record a published post ──────────────────────────────────────────────────

def record_post(
    platform: str, post_id: str, pillar: str, treatment: str,
    caption: str, image_url: str = ''
) -> int:
    """Insert a new post record. Returns internal DB id."""
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO posts (platform, post_id, pillar, treatment, caption, image_url)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (platform, post_id, pillar, treatment, caption[:500], image_url)
    )
    internal_id = cur.lastrowid
    conn.commit()
    conn.close()
    return internal_id


def record_lead(
    platform: str, source_post_id: str, phone: str,
    health_concern: str, lead_score: str
) -> int:
    """Record a new lead generated from a social post."""
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO leads (platform, source_post_id, phone, health_concern, lead_score)
           VALUES (?, ?, ?, ?, ?)""",
        (platform, source_post_id, phone, health_concern[:300], lead_score)
    )
    lead_id = cur.lastrowid
    # Increment leads_generated on the post
    conn.execute(
        "UPDATE posts SET leads_generated = leads_generated + 1 WHERE post_id = ?",
        (source_post_id,)
    )
    conn.commit()
    conn.close()
    return lead_id


def record_conversion(lead_id: int, appointment_id: str, revenue_inr: float):
    """Mark a lead as converted to a booked appointment."""
    conn = get_db()
    conn.execute(
        """UPDATE leads SET status='booked', converted_at=datetime('now'),
           appointment_id=?, revenue_inr=? WHERE id=?""",
        (appointment_id, revenue_inr, lead_id)
    )
    # Propagate revenue back to the originating post
    row = conn.execute("SELECT source_post_id FROM leads WHERE id=?", (lead_id,)).fetchone()
    if row and row['source_post_id']:
        conn.execute(
            "UPDATE posts SET bookings=bookings+1, revenue_inr=revenue_inr+? WHERE post_id=?",
            (revenue_inr, row['source_post_id'])
        )
    conn.commit()
    conn.close()


def update_post_metrics(post_id: str, impressions: int, reach: int, saves: int, comments: int):
    """Update engagement metrics fetched from the platform's insights API."""
    conn = get_db()
    conn.execute(
        """UPDATE posts SET impressions=?, reach=?, saves=?, comments=?
           WHERE post_id=?""",
        (impressions, reach, saves, comments, post_id)
    )
    conn.commit()
    conn.close()


# ── Performance analysis (feeds back to content strategy) ───────────────────

_ALLOWED_METRICS = {
    'revenue_inr', 'reach', 'impressions', 'leads_generated',
    'bookings', 'saves', 'comments', 'dms_generated',
}

def get_top_performing_content(metric: str = 'revenue_inr', limit: int = 5) -> list[dict]:
    """Return top posts ranked by a given metric."""
    # Allowlist check — prevents SQL injection via metric parameter
    if metric not in _ALLOWED_METRICS:
        metric = 'revenue_inr'
    conn = get_db()
    rows = conn.execute(
        f"SELECT * FROM posts ORDER BY {metric} DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_best_pillars() -> list[dict]:
    """Aggregate performance by content pillar — tells agent what to make more of."""
    conn = get_db()
    rows = conn.execute("""
        SELECT pillar,
               COUNT(*) as post_count,
               AVG(reach) as avg_reach,
               AVG(leads_generated) as avg_leads,
               AVG(revenue_inr) as avg_revenue,
               SUM(revenue_inr) as total_revenue
        FROM posts
        GROUP BY pillar
        ORDER BY avg_revenue DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def generate_weekly_report() -> dict:
    """Build a weekly performance summary."""
    one_week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    conn = get_db()

    totals = conn.execute("""
        SELECT COUNT(*) as posts_published,
               SUM(impressions) as total_impressions,
               SUM(reach) as total_reach,
               SUM(leads_generated) as total_leads,
               SUM(bookings) as total_bookings,
               SUM(revenue_inr) as total_revenue
        FROM posts WHERE posted_at >= ?
    """, (one_week_ago,)).fetchone()

    top_posts = conn.execute("""
        SELECT pillar, treatment, reach, leads_generated, revenue_inr
        FROM posts WHERE posted_at >= ?
        ORDER BY revenue_inr DESC LIMIT 3
    """, (one_week_ago,)).fetchall()

    lead_funnel = conn.execute("""
        SELECT lead_score, status, COUNT(*) as count
        FROM leads WHERE created_at >= ?
        GROUP BY lead_score, status
    """, (one_week_ago,)).fetchall()

    conn.close()

    return {
        'period':            f'{one_week_ago} → {datetime.now().strftime("%Y-%m-%d")}',
        'posts_published':   totals['posts_published'] or 0,
        'total_impressions': totals['total_impressions'] or 0,
        'total_reach':       totals['total_reach'] or 0,
        'total_leads':       totals['total_leads'] or 0,
        'total_bookings':    totals['total_bookings'] or 0,
        'total_revenue_inr': totals['total_revenue'] or 0,
        'top_posts':         [dict(r) for r in top_posts],
        'lead_funnel':       [dict(r) for r in lead_funnel],
        'cost_per_lead':     0,   # organic = ₹0 ad spend
        'roi_note':          'All revenue from organic content — ₹0 ad spend',
    }


def get_strategy_recommendations() -> dict:
    """
    Analyse analytics and return content strategy adjustments.
    Used by the main agent to auto-tune its content calendar.
    """
    best_pillars = get_best_pillars()
    top_posts    = get_top_performing_content(metric='leads_generated', limit=3)

    recommendations = {
        'increase_frequency':  [],
        'reduce_frequency':    [],
        'best_performing_treatments': [],
        'suggested_next_week': [],
    }

    if best_pillars:
        top = [p for p in best_pillars if p['avg_leads'] and p['avg_leads'] > 0]
        recommendations['increase_frequency'] = [p['pillar'] for p in top[:2]]
        recommendations['reduce_frequency']   = [p['pillar'] for p in best_pillars[-2:]]

    if top_posts:
        recommendations['best_performing_treatments'] = [
            p['treatment'] for p in top_posts if p.get('treatment')
        ]

    return recommendations
