"""
KayaSparsha — Publisher Agent
Takes content + media from pipeline_db and publishes to all platforms:
  - Instagram feed (image post)
  - Instagram Story
  - Facebook Page
  - Analytics recording
"""
import time

import pipeline_db as db
from agents.base_agent import BaseAgent
from instagram_poster import (
    post_instagram_image,
    post_instagram_story,
    post_facebook_page,
)
from analytics import record_post


class PublisherAgent(BaseAgent):

    def __init__(self):
        super().__init__('Publisher Agent')

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(
        self,
        run_id:      int,
        ig_caption:  str,
        ig_hashtags: str,
        story_text:  str,
        fb_caption:  str,
        image_urls:  list[str],
        topic:       str = '',
    ) -> dict:
        """
        Publish to all platforms.
        Returns { published: [...], errors: [...] }.
        """
        self._running('Preparing to publish...')
        db.log_agent(run_id, 'publisher', 'Publishing phase started')

        published: list[dict] = []
        errors:    list[str]  = []

        # Require at least one image
        if not image_urls:
            msg = 'No image URLs available — cannot publish'
            db.log_agent(run_id, 'publisher', msg, 'error')
            self._fail(RuntimeError(msg))
            raise RuntimeError(msg)

        primary_image_url = image_urls[0]

        # ── Instagram feed post ───────────────────────────────────────────────
        self._running('Posting to Instagram feed...')
        db.log_agent(run_id, 'publisher', f'Posting to Instagram with image: {primary_image_url[:60]}')
        try:
            ig_result = post_instagram_image(primary_image_url, ig_caption, ig_hashtags)
            if ig_result.get('success'):
                post_id = ig_result['post_id']
                db.save_published_post(
                    run_id    = run_id,
                    platform  = 'instagram',
                    post_id   = str(post_id),
                    caption   = ig_caption[:300],
                    media_url = primary_image_url,
                )
                # Record in marketing analytics DB
                try:
                    record_post(
                        platform  = 'instagram',
                        post_id   = str(post_id),
                        pillar    = 'education',
                        treatment = topic[:100],
                        caption   = ig_caption[:300],
                        image_url = primary_image_url,
                    )
                except Exception as ae:
                    db.log_agent(run_id, 'publisher', f'Analytics record failed (non-critical): {ae}', 'warn')

                published.append({'platform': 'instagram', 'post_id': str(post_id)})
                db.log_agent(run_id, 'publisher', f'Instagram posted ✓ (post_id: {post_id})')
            else:
                err = ig_result.get('error', 'Unknown error')
                errors.append(f'Instagram: {err}')
                db.log_agent(run_id, 'publisher', f'Instagram post failed: {err}', 'error')
        except Exception as e:
            errors.append(f'Instagram exception: {e}')
            db.log_agent(run_id, 'publisher', f'Instagram exception: {e}', 'error')

        time.sleep(5)  # avoid rate limiting between posts

        # ── Instagram Story ───────────────────────────────────────────────────
        story_image_url = image_urls[1] if len(image_urls) > 1 else primary_image_url
        self._running('Posting Instagram Story...')
        try:
            story_result = post_instagram_story(story_image_url)
            if story_result.get('success'):
                db.save_published_post(
                    run_id    = run_id,
                    platform  = 'instagram_story',
                    post_id   = str(story_result.get('post_id', '')),
                    caption   = story_text[:200],
                    media_url = story_image_url,
                )
                published.append({'platform': 'instagram_story', 'post_id': str(story_result.get('post_id', ''))})
                db.log_agent(run_id, 'publisher', 'Instagram Story posted ✓')
            else:
                err = str(story_result.get('error', 'Story post failed'))
                errors.append(f'Story: {err}')
                db.log_agent(run_id, 'publisher', f'Story post failed: {err}', 'warn')
        except Exception as e:
            errors.append(f'Story exception: {e}')
            db.log_agent(run_id, 'publisher', f'Story exception: {e}', 'warn')

        time.sleep(5)

        # ── Facebook Page ─────────────────────────────────────────────────────
        fb_image_url = image_urls[2] if len(image_urls) > 2 else primary_image_url
        self._running('Posting to Facebook Page...')
        try:
            fb_full_msg = f"{fb_caption}\n\n🌐 kayasparshaclinic.com | 📞 +91 96062 09376"
            fb_result   = post_facebook_page(fb_full_msg, image_url=fb_image_url)
            if fb_result.get('success'):
                fb_post_id = str(fb_result.get('post_id', ''))
                db.save_published_post(
                    run_id    = run_id,
                    platform  = 'facebook',
                    post_id   = fb_post_id,
                    caption   = fb_caption[:300],
                    media_url = fb_image_url,
                )
                published.append({'platform': 'facebook', 'post_id': fb_post_id})
                db.log_agent(run_id, 'publisher', f'Facebook posted ✓ (post_id: {fb_post_id})')
            else:
                err = str(fb_result.get('error', 'FB post failed'))
                errors.append(f'Facebook: {err}')
                db.log_agent(run_id, 'publisher', f'Facebook post failed: {err}', 'warn')
        except Exception as e:
            errors.append(f'Facebook exception: {e}')
            db.log_agent(run_id, 'publisher', f'Facebook exception: {e}', 'warn')

        # ── Summary ───────────────────────────────────────────────────────────
        summary = f'{len(published)} platform(s) posted'
        if errors:
            summary += f', {len(errors)} error(s)'
        self._done(summary)
        db.log_agent(
            run_id, 'publisher',
            f'Publishing complete: {len(published)} published, {len(errors)} errors'
        )

        return {'published': published, 'errors': errors}
