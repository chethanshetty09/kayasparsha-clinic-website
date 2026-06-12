"""
KayaSparsha Marketing Agent — APScheduler Autonomous Cron Engine
Runs all marketing tasks on a fixed schedule with no manual intervention.

Schedule (IST):
  Sunday   09:00  → Generate next week's content calendar
  Daily    08:30  → Post to Instagram + Facebook + story
  Mon/Wed/Fri  08:45  → Google Business Profile post
  Tuesday  10:00  → WhatsApp broadcast to opted-in patients
  Daily    18:00  → Refresh post metrics + monitor comments
  Sunday   20:00  → Weekly analytics report (logged)

Start with:
  python scheduler.py
  OR via agent.py start_scheduler
"""

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s — %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
logger = logging.getLogger('kaya_scheduler')


# ── Job functions (imported lazily to avoid circular imports at module load) ──

def job_generate_weekly():
    """Sunday 09:00 — generate and cache next 7 days of content."""
    logger.info('JOB: Weekly content generation starting')
    try:
        from agent import run_weekly
        posts = run_weekly()
        logger.info(f'JOB: Weekly batch done — {len(posts)} posts queued')
    except Exception as e:
        logger.error(f'JOB: Weekly generation failed: {e}', exc_info=True)


def job_daily_post():
    """Daily 08:30 — publish today's post to Instagram + Facebook + story."""
    logger.info('JOB: Daily post starting')
    try:
        from agent import run_daily
        result = run_daily()
        logger.info(f'JOB: Daily post result: {result}')
    except Exception as e:
        logger.error(f'JOB: Daily post failed: {e}', exc_info=True)


def job_whatsapp_broadcast():
    """Tuesday 10:00 — send wellness tip broadcast."""
    logger.info('JOB: WhatsApp broadcast starting')
    try:
        from agent import send_weekly_broadcast
        results = send_weekly_broadcast()
        logger.info(f'JOB: Broadcast done — sent {results["sent"]}, failed {results["failed"]}')
    except Exception as e:
        logger.error(f'JOB: WhatsApp broadcast failed: {e}', exc_info=True)


def job_refresh_metrics():
    """Daily 18:00 — pull fresh engagement metrics from Instagram API."""
    logger.info('JOB: Metrics refresh starting')
    try:
        from analytics import get_top_performing_content, update_post_metrics
        from instagram_poster import get_post_insights

        recent_posts = get_top_performing_content(metric='posted_at', limit=7)
        for post in recent_posts:
            if not post.get('post_id'):
                continue
            insights = get_post_insights(post['post_id'])
            update_post_metrics(
                post_id     = post['post_id'],
                impressions = insights.get('impressions', 0),
                reach       = insights.get('reach', 0),
                saves       = insights.get('saved', 0),
                comments    = insights.get('comments', 0),
            )
        logger.info(f'JOB: Updated metrics for {len(recent_posts)} posts')
    except Exception as e:
        logger.error(f'JOB: Metrics refresh failed: {e}', exc_info=True)


def job_monitor_comments():
    """Daily 18:05 — reply to booking-intent comments."""
    logger.info('JOB: Comment monitoring starting')
    try:
        from analytics import get_top_performing_content
        from agent import monitor_and_reply_comments

        recent_posts = get_top_performing_content(metric='posted_at', limit=7)
        post_ids = [p['post_id'] for p in recent_posts if p.get('post_id')]
        monitor_and_reply_comments(post_ids)
        logger.info(f'JOB: Monitored comments on {len(post_ids)} posts')
    except Exception as e:
        logger.error(f'JOB: Comment monitor failed: {e}', exc_info=True)


def job_reply_reviews():
    """Monday 09:00 — auto-reply to unanswered Google reviews."""
    logger.info('JOB: Google review replies starting')
    try:
        from google_business import process_unanswered_reviews
        from content_generator import generate_review_response
        stats = process_unanswered_reviews(generate_review_response)
        logger.info(f'JOB: Review replies done: {stats}')
    except Exception as e:
        logger.error(f'JOB: Review reply failed: {e}', exc_info=True)


def job_weekly_report():
    """Sunday 20:00 — log analytics report."""
    logger.info('JOB: Weekly report starting')
    try:
        from agent import print_weekly_report
        print_weekly_report()
    except Exception as e:
        logger.error(f'JOB: Weekly report failed: {e}', exc_info=True)


# ── Scheduler setup ───────────────────────────────────────────────────────────

def start_scheduler():
    """Start the blocking scheduler. Call from agent.py or run directly."""
    scheduler = BlockingScheduler(timezone='Asia/Kolkata')

    # Sunday 09:00 IST — generate next week's content
    scheduler.add_job(
        job_generate_weekly,
        CronTrigger(day_of_week='sun', hour=9, minute=0),
        id='weekly_generation',
        name='Weekly content calendar generation',
        misfire_grace_time=3600,
    )

    # Daily 08:30 IST — publish today's post
    scheduler.add_job(
        job_daily_post,
        CronTrigger(hour=8, minute=30),
        id='daily_post',
        name='Daily Instagram + Facebook post',
        misfire_grace_time=1800,
    )

    # Tuesday 10:00 IST — WhatsApp broadcast
    scheduler.add_job(
        job_whatsapp_broadcast,
        CronTrigger(day_of_week='tue', hour=10, minute=0),
        id='whatsapp_broadcast',
        name='Weekly WhatsApp wellness broadcast',
        misfire_grace_time=1800,
    )

    # Daily 18:00 IST — refresh engagement metrics
    scheduler.add_job(
        job_refresh_metrics,
        CronTrigger(hour=18, minute=0),
        id='refresh_metrics',
        name='Refresh Instagram engagement metrics',
        misfire_grace_time=1800,
    )

    # Daily 18:05 IST — monitor comments and reply
    scheduler.add_job(
        job_monitor_comments,
        CronTrigger(hour=18, minute=5),
        id='monitor_comments',
        name='Monitor and reply to booking-intent comments',
        misfire_grace_time=1800,
    )

    # Monday 09:00 IST — reply to Google reviews
    scheduler.add_job(
        job_reply_reviews,
        CronTrigger(day_of_week='mon', hour=9, minute=0),
        id='reply_reviews',
        name='Auto-reply to unanswered Google reviews',
        misfire_grace_time=3600,
    )

    # Sunday 20:00 IST — weekly analytics report
    scheduler.add_job(
        job_weekly_report,
        CronTrigger(day_of_week='sun', hour=20, minute=0),
        id='weekly_report',
        name='Weekly analytics report',
        misfire_grace_time=3600,
    )

    logger.info('KayaSparsha Marketing Scheduler started. Jobs:')
    for job in scheduler.get_jobs():
        logger.info(f'  • {job.name}  →  next: {job.next_run_time}')

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info('Scheduler stopped.')


if __name__ == '__main__':
    start_scheduler()
