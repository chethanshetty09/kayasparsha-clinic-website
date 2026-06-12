"""
KayaSparsha Marketing Agent — Main Orchestrator
Ties together content generation, image creation, posting, lead capture, and analytics.

Run modes:
  python agent.py run_daily       → post today's content across all platforms
  python agent.py run_weekly      → generate + schedule next 7 days of content
  python agent.py send_broadcast  → send WhatsApp wellness tip to opted-in patients
  python agent.py reply_reviews   → auto-reply to unanswered Google reviews
  python agent.py weekly_report   → print/log weekly analytics report
  python agent.py start_scheduler → start the autonomous APScheduler daemon
"""

import sys
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import config
import analytics
from content_generator import (
    generate_instagram_post,
    generate_weekly_batch,
    generate_whatsapp_broadcast,
    generate_review_response,
    generate_google_business_post,
    generate_story,
)
from image_generator import get_image_url
from instagram_poster import (
    post_instagram_image,
    post_instagram_story,
    post_facebook_page,
    get_comments,
    reply_to_comment,
    get_instagram_conversations,
    send_instagram_dm,
)
from whatsapp_agent import (
    broadcast_wellness_tip,
    get_opted_in_numbers,
    send_appointment_reminder,
)
from google_business import create_local_post, process_unanswered_reviews
from analytics import (
    init_db,
    record_post,
    generate_weekly_report,
    get_strategy_recommendations,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _log(msg: str):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{ts}] {msg}', flush=True)


def _load_weekly_queue() -> list[dict]:
    """Load pre-generated weekly content queue from disk."""
    queue_path = Path(config.IMAGE_UPLOAD_DIR) / 'weekly_queue.json'
    if queue_path.exists():
        with open(queue_path) as f:
            return json.load(f)
    return []


def _save_weekly_queue(posts: list[dict]):
    """Persist weekly content queue to disk."""
    queue_path = Path(config.IMAGE_UPLOAD_DIR)
    queue_path.mkdir(parents=True, exist_ok=True)
    with open(queue_path / 'weekly_queue.json', 'w') as f:
        json.dump(posts, f, indent=2)
    _log(f'Saved {len(posts)}-post weekly queue to disk.')


# ── Core publishing pipeline ──────────────────────────────────────────────────

def publish_post(post: dict, platform: str = 'instagram') -> dict:
    """
    Full pipeline for one post:
    1. Generate image with DALL·E 3
    2. Upload to public hosting
    3. Publish to platform
    4. Record in analytics DB

    Returns: { success, post_id, image_url, error }
    """
    _log(f'Publishing [{platform}] pillar={post.get("pillar")} treatment={post.get("treatment")}')

    # 1. Generate image
    try:
        image_url = get_image_url(post['image_prompt'])
        _log(f'Image ready: {image_url}')
    except Exception as e:
        _log(f'Image generation failed: {e}')
        return {'success': False, 'error': f'Image gen failed: {e}'}

    # 2. Publish
    result = {'success': False, 'post_id': None}

    if platform == 'instagram':
        result = post_instagram_image(image_url, post['caption'], post['hashtags'])

    elif platform == 'facebook':
        full_msg = f"{post['caption']}\n\n{post['hashtags']}"
        result = post_facebook_page(full_msg, image_url=image_url)

    elif platform == 'both':
        ig_result = post_instagram_image(image_url, post['caption'], post['hashtags'])
        full_msg  = f"{post['caption']}\n\n{post['hashtags']}"
        fb_result = post_facebook_page(full_msg, image_url=image_url)
        result = {
            'success':       ig_result['success'],
            'post_id':       ig_result.get('post_id'),
            'fb_post_id':    fb_result.get('post_id'),
            'image_url':     image_url,
        }

    # 3. Record in analytics
    if result.get('success'):
        internal_id = record_post(
            platform  = platform,
            post_id   = str(result.get('post_id', '')),
            pillar    = post.get('pillar', ''),
            treatment = post.get('treatment', ''),
            caption   = post.get('caption', ''),
            image_url = image_url,
        )
        _log(f'Recorded in analytics DB — internal id {internal_id}')
    else:
        _log(f'Publish failed: {result.get("error")}')

    result['image_url'] = image_url
    return result


def post_story_for_today():
    """Generate and post an Instagram Story (portrait format)."""
    story = generate_story()
    # Stories need a background image; generate one
    bg_url = get_image_url(story.get('background_desc', 'Calm Ayurvedic clinic interior'), size='1024x1792')
    result = post_instagram_story(bg_url)
    _log(f'Story posted: {result}')
    return result


# ── Daily run ────────────────────────────────────────────────────────────────

def run_daily():
    """
    Daily posting task:
    - Pick today's post from the weekly queue (or generate on-the-fly)
    - Publish to Instagram + Facebook
    - Post a story
    - Publish a Google Business update
    - Check comments for booking intent and reply
    """
    _log('=== Daily run started ===')
    init_db()

    # Get today's post from queue, or generate fresh
    queue = _load_weekly_queue()
    today_name = datetime.now().strftime('%A')  # e.g. 'Monday'

    post = next((p for p in queue if p.get('day') == today_name), None)

    if not post:
        _log(f'No queued post for {today_name} — generating on the fly')
        post = generate_instagram_post()

    # Publish to Instagram + Facebook
    result = publish_post(post, platform='both')
    _log(f'Main post result: {result}')

    # Publish Instagram Story
    try:
        post_story_for_today()
    except Exception as e:
        _log(f'Story post failed (non-critical): {e}')

    # Google Business post (3× per week: Mon, Wed, Fri)
    if datetime.now().weekday() in (0, 2, 4):
        try:
            gb_data = generate_google_business_post()
            create_local_post(
                summary              = gb_data['summary'],
                call_to_action_type  = gb_data.get('call_to_action_type', 'BOOK'),
                call_to_action_url   = gb_data.get('call_to_action_url', 'https://kayasparshaclinic.com/contact#appointment'),
            )
        except Exception as e:
            _log(f'Google Business post failed (non-critical): {e}')

    _log('=== Daily run complete ===')
    return result


# ── Weekly batch ─────────────────────────────────────────────────────────────

def run_weekly():
    """
    Generate and cache a full 7-day content calendar.
    Run every Sunday to prepare the coming week.
    Also sends WhatsApp broadcast and replies to Google reviews.
    """
    _log('=== Weekly batch generation started ===')

    # Pull strategy recommendations from analytics
    recs = get_strategy_recommendations()
    best_treatments = recs.get('best_performing_treatments', [])
    _log(f'Strategy: increase {recs.get("increase_frequency")}, best treatments {best_treatments}')

    # Generate 7-day batch
    posts = generate_weekly_batch(treatments=best_treatments or None)
    _save_weekly_queue(posts)

    # Also reply to unanswered Google reviews
    try:
        stats = process_unanswered_reviews(generate_review_response)
        _log(f'Google review replies: {stats}')
    except Exception as e:
        _log(f'Review reply failed (non-critical): {e}')

    _log(f'=== Weekly batch done: {len(posts)} posts queued ===')
    return posts


# ── WhatsApp broadcast ────────────────────────────────────────────────────────

def send_weekly_broadcast():
    """
    Send weekly WhatsApp wellness tip to all opted-in numbers.
    Run every Tuesday at 10:00 AM IST.
    """
    _log('=== WhatsApp broadcast started ===')

    broadcast_data = generate_whatsapp_broadcast()
    message = broadcast_data.get('message', '')
    _log(f'Broadcasting topic: {broadcast_data.get("topic")}')

    phone_numbers = get_opted_in_numbers()
    _log(f'Opted-in numbers: {len(phone_numbers)}')

    if not phone_numbers:
        _log('No opted-in numbers found — skipping broadcast')
        return {'sent': 0, 'failed': 0}

    results = broadcast_wellness_tip(phone_numbers, message)
    _log(f'Broadcast results: {results}')
    return results


# ── Comment monitoring ────────────────────────────────────────────────────────

def monitor_and_reply_comments(post_ids: list[str]):
    """
    Check comments on recent posts for booking intent.
    Reply with a warm CTA directing them to DM or WhatsApp.
    """
    from content_generator import classify_lead_intent

    BOOKING_REPLY = (
        "🌿 Thank you for your interest! Please DM us or WhatsApp "
        "+91 96062 09376 to book your appointment. "
        "We'd love to welcome you to KayaSparsha 🙏"
    )

    for post_id in post_ids:
        try:
            comments = get_comments(post_id)
            for comment in comments:
                text = comment.get('text', '')
                if not text:
                    continue
                classification = classify_lead_intent(text)
                if classification.get('intent') in ('booking_intent', 'price_inquiry', 'health_question'):
                    reply_to_comment(comment['id'], BOOKING_REPLY)
                    _log(f'Replied to comment {comment["id"]} (intent: {classification["intent"]})')
                    time.sleep(2)   # Rate-limit politely
        except Exception as e:
            _log(f'Comment monitor error for post {post_id}: {e}')


# ── Analytics report ──────────────────────────────────────────────────────────

def print_weekly_report():
    """Print a formatted weekly performance report to stdout."""
    report = generate_weekly_report()

    print('\n' + '═' * 60)
    print(f'  KayaSparsha Weekly Report  |  {report["period"]}')
    print('═' * 60)
    print(f'  Posts published   : {report["posts_published"]}')
    print(f'  Total reach       : {report["total_reach"]:,}')
    print(f'  Total impressions : {report["total_impressions"]:,}')
    print(f'  Leads generated   : {report["total_leads"]}')
    print(f'  Bookings          : {report["total_bookings"]}')
    print(f'  Revenue (INR)     : ₹{report["total_revenue_inr"]:,.0f}')
    print(f'  {report["roi_note"]}')

    if report['top_posts']:
        print('\n  Top posts this week:')
        for p in report['top_posts']:
            print(f'    • [{p["pillar"]}] {p["treatment"]} — reach {p["reach"]}, leads {p["leads_generated"]}, ₹{p["revenue_inr"]:.0f}')

    if report['lead_funnel']:
        print('\n  Lead funnel:')
        for l in report['lead_funnel']:
            print(f'    {l["lead_score"]:>5} / {l["status"]:<10} : {l["count"]}')

    print('═' * 60 + '\n')
    return report


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == '__main__':
    command = sys.argv[1] if len(sys.argv) > 1 else 'help'

    if command == 'run_daily':
        run_daily()

    elif command == 'run_weekly':
        run_weekly()

    elif command == 'send_broadcast':
        send_weekly_broadcast()

    elif command == 'reply_reviews':
        stats = process_unanswered_reviews(generate_review_response)
        print(f'Review reply stats: {stats}')

    elif command == 'weekly_report':
        print_weekly_report()

    elif command == 'start_scheduler':
        from scheduler import start_scheduler
        start_scheduler()

    else:
        print("""
KayaSparsha Marketing Agent

Usage:
  python agent.py run_daily       Post today's content to all platforms
  python agent.py run_weekly      Generate next week's content calendar
  python agent.py send_broadcast  Send WhatsApp wellness tip broadcast
  python agent.py reply_reviews   Auto-reply to unanswered Google reviews
  python agent.py weekly_report   Print weekly performance report
  python agent.py start_scheduler Start the autonomous scheduler daemon
        """)
