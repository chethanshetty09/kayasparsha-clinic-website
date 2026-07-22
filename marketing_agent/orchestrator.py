"""
KayaSparsha — Multi-Agent Marketing Orchestrator
Coordinates the Research → Content → Media → Publisher pipeline.

Usage:
  python orchestrator.py run              Run the full pipeline once now
  python orchestrator.py run --topic "X"  Run with a specific topic hint
  python orchestrator.py status           Show status of recent pipeline runs
  python orchestrator.py history          Show recent published posts
  python orchestrator.py start_scheduler  Start the autonomous cron scheduler

Scheduler (via APScheduler):
  - Full pipeline: every day at 08:00 IST (configurable in config.py)
  - Research-only deep dive: every Sunday at 07:00 IST
"""

import sys
import time
import argparse
import threading
from datetime import datetime

import config
import pipeline_db as db
from agents.research_agent  import ResearchAgent
from agents.content_agent   import ContentAgent
from agents.media_agent     import MediaAgent
from agents.publisher_agent import PublisherAgent


# ── Global agent singletons (shared for dashboard visibility) ─────────────────
research_agent  = ResearchAgent()
content_agent   = ContentAgent()
media_agent     = MediaAgent()
publisher_agent = PublisherAgent()

ALL_AGENTS = [research_agent, content_agent, media_agent, publisher_agent]


# ── Pipeline ──────────────────────────────────────────────────────────────────

def run_pipeline(
    trigger:    str  = 'manual',
    topic_hint: str  = '',
    publish:    bool = True,
) -> dict:
    """
    Execute the full 4-stage pipeline:
      1. Research  — discover trending topics
      2. Content   — write platform-specific copy
      3. Media     — generate images + Reel
      4. Publisher — post to Instagram, Facebook

    Returns a summary dict with results from each stage.
    """
    run_id = db.start_run(trigger=trigger, topic_hint=topic_hint)
    db.log_agent(run_id, 'orchestrator', f'Pipeline started (trigger={trigger}, topic="{topic_hint}")')
    summary: dict = {'run_id': run_id, 'stages': {}}

    try:
        # ── Stage 1: Research ─────────────────────────────────────────────────
        db.log_agent(run_id, 'orchestrator', '▶ Stage 1/4 — Research')
        brief = research_agent.run(run_id=run_id, topic_hint=topic_hint)
        summary['stages']['research'] = {
            'topic': brief.get('topic'),
            'brief_id': brief.get('brief_id'),
        }

        # ── Stage 2: Content ──────────────────────────────────────────────────
        db.log_agent(run_id, 'orchestrator', '▶ Stage 2/4 — Content Writing')
        content_result = content_agent.run(run_id=run_id, brief=brief)
        summary['stages']['content'] = {
            'content_ids': content_result.get('content_ids', []),
        }

        ig_item       = content_result.get('ig_item', {})
        ig_caption    = ig_item.get('caption', '')
        ig_hashtags   = ig_item.get('hashtags', '')
        image_prompts = content_result.get('image_prompts', [])

        # Collect other platform content
        items    = content_result.get('items', [])
        fb_item  = next((i for i in items if i.get('platform') == 'facebook'), {})
        story_item = next((i for i in items if i.get('platform') == 'story'), {})
        fb_caption = fb_item.get('caption', ig_caption)
        story_text = story_item.get('caption', '')

        # ── Stage 3: Media ────────────────────────────────────────────────────
        db.log_agent(run_id, 'orchestrator', '▶ Stage 3/4 — Media Generation')
        media_result = media_agent.run(
            run_id        = run_id,
            image_prompts = image_prompts,
            ig_caption    = ig_caption,
            key_points    = brief.get('key_points', []),
            topic         = brief.get('topic', ''),
        )
        summary['stages']['media'] = {
            'images':     len(media_result.get('image_urls', [])),
            'video':      bool(media_result.get('video_path')),
            'image_urls': media_result.get('image_urls', []),
        }

        # ── Stage 4: Submit for approval ──────────────────────────────────────
        # Posts are no longer published directly. They are pushed to the clinic
        # backend as drafts, reviewed by a human in /admin → Marketing, and
        # published by publish_approved() (polled by the scheduler) once approved.
        if publish:
            db.log_agent(run_id, 'orchestrator', '▶ Stage 4/4 — Submitting for approval')
            import clinic_sync
            draft = clinic_sync.submit_draft(
                agent_run_id = run_id,
                topic        = brief.get('topic', ''),
                ig_caption   = ig_caption,
                ig_hashtags  = ig_hashtags,
                fb_caption   = fb_caption,
                story_text   = story_text,
                image_paths  = media_result.get('image_paths', []),
            )
            db.log_agent(run_id, 'orchestrator',
                         f'Draft #{draft["id"]} submitted — awaiting approval in /admin → Marketing')
            clinic_sync.push_log('orchestrator',
                                 f'New draft #{draft["id"]} ready for review: {brief.get("topic", "")}')
            summary['stages']['approval'] = {'post_id': draft['id'], 'status': 'pending_review'}
        else:
            db.log_agent(run_id, 'orchestrator', '▶ Stage 4/4 — Submission skipped (dry-run mode)')
            summary['stages']['approval'] = {'skipped': True}

        # ── Done ──────────────────────────────────────────────────────────────
        db.finish_run(run_id, status='done')
        db.log_agent(run_id, 'orchestrator', '✅ Pipeline completed successfully')
        summary['status'] = 'done'

    except Exception as exc:
        db.finish_run(run_id, status='error')
        db.log_agent(run_id, 'orchestrator', f'❌ Pipeline failed: {exc}', 'error')
        summary['status']  = 'error'
        summary['error']   = str(exc)
        import traceback
        traceback.print_exc()

    return summary


def publish_approved() -> list[dict]:
    """
    Poll the clinic backend for admin-approved posts and publish them.

    Images are RE-UPLOADED from local paths at publish time because the
    preview URLs created during generation (tmpfiles.org fallback) expire
    after ~1 hour — an approval delay would otherwise break every publish.
    """
    import os
    import clinic_sync

    results: list[dict] = []
    try:
        approved = clinic_sync.fetch_approved()
    except Exception as exc:
        print(f'publish_approved: could not reach clinic backend: {exc}')
        return results

    for post in approved:
        post_id = post['id']
        if not clinic_sync.claim(post_id):
            continue  # another worker claimed it
        clinic_sync.push_log('publisher', f'Publishing approved post #{post_id}...')
        try:
            # Fresh image upload from local files
            image_urls = []
            for path in post.get('image_paths', []):
                if os.path.isfile(path):
                    image_urls.append(media_agent._upload(path))
            if not image_urls:
                raise RuntimeError(
                    'No local image files found — were they deleted since generation?')

            pub_result = publisher_agent.run(
                run_id      = post.get('agent_run_id') or 0,
                ig_caption  = post.get('caption', ''),
                ig_hashtags = post.get('hashtags', ''),
                story_text  = post.get('story_text', ''),
                fb_caption  = post.get('fb_caption', ''),
                image_urls  = image_urls,
                topic       = post.get('topic', ''),
            )
            # publisher_agent collects per-platform errors instead of raising —
            # only mark published if at least one platform actually succeeded.
            if not pub_result.get('published'):
                errors = '; '.join(pub_result.get('errors', [])) or 'all platforms failed'
                raise RuntimeError(errors)

            clinic_sync.mark_published(post_id, pub_result)
            clinic_sync.push_log('publisher', f'✅ Post #{post_id} published')
            results.append({'post_id': post_id, 'status': 'published'})
        except Exception as exc:
            clinic_sync.mark_failed(post_id, str(exc))
            clinic_sync.push_log('publisher', f'❌ Post #{post_id} failed: {exc}', 'error')
            results.append({'post_id': post_id, 'status': 'failed', 'error': str(exc)})
    return results


def run_pipeline_async(trigger: str = 'scheduled', topic_hint: str = '') -> threading.Thread:
    """Run the pipeline in a background thread (used by APScheduler)."""
    t = threading.Thread(
        target=run_pipeline,
        kwargs={'trigger': trigger, 'topic_hint': topic_hint},
        daemon=True,
        name='kaya-pipeline',
    )
    t.start()
    return t


# ── Scheduler ─────────────────────────────────────────────────────────────────

def start_scheduler():
    """
    Start the APScheduler autonomous scheduler.
    Runs the full pipeline on a daily schedule (configurable in config.py).
    """
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.cron import CronTrigger
    import pytz

    IST = pytz.timezone('Asia/Kolkata')
    scheduler = BlockingScheduler(timezone=IST)

    # ── Daily post (morning) ──────────────────────────────────────────────────
    morning_time = config.SCHEDULE.get('morning_post', '08:00').split(':')
    scheduler.add_job(
        func    = run_pipeline_async,
        trigger = CronTrigger(hour=int(morning_time[0]), minute=int(morning_time[1]), timezone=IST),
        kwargs  = {'trigger': 'scheduled_morning'},
        id      = 'morning_post',
        name    = 'Morning post pipeline',
    )

    # ── Evening post ──────────────────────────────────────────────────────────
    evening_time = config.SCHEDULE.get('evening_post', '19:30').split(':')
    scheduler.add_job(
        func    = run_pipeline_async,
        trigger = CronTrigger(hour=int(evening_time[0]), minute=int(evening_time[1]), timezone=IST),
        kwargs  = {'trigger': 'scheduled_evening'},
        id      = 'evening_post',
        name    = 'Evening post pipeline',
    )

    # ── Publish approved posts (poll every 10 minutes) ────────────────────────
    scheduler.add_job(
        func    = publish_approved,
        trigger = 'interval',
        minutes = 10,
        id      = 'publish_approved',
        name    = 'Publish admin-approved posts',
    )

    # ── Deep research (Sunday only) ───────────────────────────────────────────
    scheduler.add_job(
        func    = run_pipeline_async,
        trigger = CronTrigger(day_of_week='sun', hour=7, minute=0, timezone=IST),
        kwargs  = {'trigger': 'deep_research_sunday'},
        id      = 'deep_research',
        name    = 'Sunday deep research',
    )

    print(f'\n🌿 KayaSparsha Multi-Agent Scheduler started at {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    print(f'   Morning post  : {morning_time[0]}:{morning_time[1]} IST daily')
    print(f'   Evening post  : {evening_time[0]}:{evening_time[1]} IST daily')
    print(f'   Deep research : Sunday 07:00 IST')
    print(f'   Press Ctrl+C to stop.\n')

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print('\nScheduler stopped.')


# ── CLI display helpers ───────────────────────────────────────────────────────

def _print_status():
    """Print current agent statuses and recent run history."""
    print('\n' + '═' * 65)
    print('  KayaSparsha Multi-Agent Orchestrator — Current Status')
    print('═' * 65)

    print('\n  AGENTS:')
    status_icon = {
        'idle':    '⏸️ ',
        'running': '▶️ ',
        'success': '✅',
        'error':   '❌',
    }
    for agent in ALL_AGENTS:
        r = agent.report()
        icon = status_icon.get(r['status'], '•')
        print(f'  {icon}  {r["name"]:<18}  {r["status"]:<8}  last: {r["last_run"]}  runs: {r["run_count"]}')
        if r.get('error'):
            print(f'       └─ Error: {r["error"][:60]}')

    print('\n  RECENT PIPELINE RUNS:')
    runs = db.get_recent_runs(limit=5)
    if not runs:
        print('  (no runs yet)')
    for run in runs:
        icon = '✅' if run['status'] == 'done' else ('❌' if run['status'] == 'error' else '▶️ ')
        started  = run.get('started_at', '')[:16]
        finished = run.get('finished_at', 'running')
        if finished and finished != 'running':
            finished = finished[:16]
        print(f'  {icon}  Run #{run["id"]}  {run["trigger"]:<20}  {started}  topic: {run.get("topic_hint","")[:30]}')

    print('═' * 65 + '\n')


def _print_history():
    """Print recent published posts."""
    print('\n' + '═' * 65)
    print('  Recent Published Posts')
    print('═' * 65)
    posts = db.get_recent_posts(limit=15)
    if not posts:
        print('  (no posts yet)')
    for p in posts:
        ts = p.get('published_at', '')[:16]
        cap = p.get('caption', '')[:50]
        print(f'  [{ts}]  {p["platform"]:<18}  post_id: {p.get("post_id",""):>18}  "{cap}"')
    print('═' * 65 + '\n')


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='KayaSparsha Multi-Agent Marketing Orchestrator')
    parser.add_argument('command', nargs='?', default='help',
                        choices=['run', 'status', 'history', 'start_scheduler',
                                 'publish_approved', 'help'])
    parser.add_argument('--topic',   default='', help='Topic hint for the research agent')
    parser.add_argument('--dry-run', action='store_true', help='Run pipeline but skip publishing')
    args = parser.parse_args()

    if args.command == 'run':
        print(f'\n🌿 Starting KayaSparsha pipeline ({datetime.now().strftime("%Y-%m-%d %H:%M")})\n')
        result = run_pipeline(
            trigger    = 'manual',
            topic_hint = args.topic,
            publish    = not args.dry_run,
        )
        print(f'\nResult: {result["status"]}')
        if result.get('error'):
            print(f'Error: {result["error"]}')

    elif args.command == 'status':
        _print_status()

    elif args.command == 'history':
        _print_history()

    elif args.command == 'publish_approved':
        print('\n🌿 Checking for admin-approved posts...\n')
        outcomes = publish_approved()
        if not outcomes:
            print('Nothing approved and waiting. Approve posts in /admin → Marketing first.')
        for o in outcomes:
            print(f'  Post #{o["post_id"]}: {o["status"]}' +
                  (f' — {o["error"]}' if o.get('error') else ''))

    elif args.command == 'start_scheduler':
        start_scheduler()

    else:
        print("""
🌿 KayaSparsha Multi-Agent Marketing Orchestrator

Commands:
  python orchestrator.py run                    Run full pipeline now
  python orchestrator.py run --topic "Monsoon"  Run with specific topic
  python orchestrator.py run --dry-run          Research + generate, skip submission
  python orchestrator.py publish_approved       Publish posts approved in /admin
  python orchestrator.py status                 Show agent + pipeline status
  python orchestrator.py history                Show recent published posts
  python orchestrator.py start_scheduler        Start autonomous daily scheduler

Pipeline stages:
  1. Research Agent  → Finds trending Ayurvedic topics from web
  2. Content Agent   → Writes captions for Instagram, Facebook, WhatsApp
  3. Media Agent     → Generates images + Reel MP4
  4. Publisher Agent → Posts to Instagram, Facebook; records analytics
        """)
