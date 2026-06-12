"""
KayaSparsha Marketing Agent — Instagram & Facebook Poster
Uses Meta Graph API to publish posts, stories, and handle DMs.
"""
import requests
import time
import config

BASE = 'https://graph.facebook.com/v18.0'


def _headers():
    return {'Authorization': f'Bearer {config.META_ACCESS_TOKEN}'}


# ── Instagram Feed Post ──────────────────────────────────────────────────────

def post_instagram_image(image_url: str, caption: str, hashtags: str) -> dict:
    """
    Publish a single-image post to Instagram.
    Two-step: create container → publish.
    Returns: { success, post_id, error }
    """
    full_caption = f"{caption}\n\n{hashtags}"

    # Step 1: Create media container
    container_res = requests.post(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/media',
        params={
            'image_url':  image_url,
            'caption':    full_caption,
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    container_data = container_res.json()

    if 'error' in container_data:
        return {'success': False, 'error': container_data['error']['message']}

    container_id = container_data['id']

    # Step 2: Wait for container to be ready, then publish
    for attempt in range(6):
        status_res = requests.get(
            f'{BASE}/{container_id}',
            params={'fields': 'status_code', 'access_token': config.META_ACCESS_TOKEN}
        )
        status = status_res.json().get('status_code', '')
        if status == 'FINISHED':
            break
        if status == 'ERROR':
            return {'success': False, 'error': 'Container processing failed'}
        time.sleep(5)
    else:
        return {'success': False, 'error': 'Container timed out'}

    # Publish
    publish_res = requests.post(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/media_publish',
        params={
            'creation_id': container_id,
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    result = publish_res.json()

    if 'id' in result:
        print(f'[IG] Posted: {result["id"]}')
        return {'success': True, 'post_id': result['id']}
    else:
        return {'success': False, 'error': result.get('error', {}).get('message', 'Unknown error')}


def post_instagram_story(image_url: str) -> dict:
    """Post an image story to Instagram."""
    container_res = requests.post(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/media',
        params={
            'image_url':    image_url,
            'media_type':   'STORIES',
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    container_id = container_res.json().get('id')
    if not container_id:
        return {'success': False, 'error': 'Container creation failed'}

    time.sleep(8)

    publish_res = requests.post(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/media_publish',
        params={
            'creation_id':  container_id,
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    result = publish_res.json()
    return {'success': 'id' in result, 'post_id': result.get('id'), 'error': result.get('error')}


# ── Facebook Page Post ───────────────────────────────────────────────────────

def post_facebook_page(message: str, image_url: str = None, link: str = None) -> dict:
    """Post to Facebook Page (mirrors Instagram content + can add links)."""
    if not config.FACEBOOK_PAGE_ID:
        return {'success': False, 'error': 'FACEBOOK_PAGE_ID not configured'}

    params = {'message': message, 'access_token': config.META_ACCESS_TOKEN}
    if link:
        params['link'] = link

    endpoint = f'{BASE}/{config.FACEBOOK_PAGE_ID}/'

    if image_url:
        endpoint += 'photos'
        params['url'] = image_url
    else:
        endpoint += 'feed'

    res = requests.post(endpoint, params=params)
    result = res.json()
    return {'success': 'id' in result or 'post_id' in result, 'post_id': result.get('id'), 'error': result.get('error')}


# ── DM / Inbox monitoring ────────────────────────────────────────────────────

def get_instagram_conversations(limit: int = 10) -> list:
    """Fetch recent Instagram DM conversations."""
    res = requests.get(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/conversations',
        params={
            'fields':       'participants,messages{message,from,created_time}',
            'access_token': config.META_ACCESS_TOKEN,
            'limit':        limit,
        }
    )
    data = res.json()
    return data.get('data', [])


def send_instagram_dm(recipient_id: str, message: str) -> dict:
    """Send a DM reply to an Instagram user."""
    res = requests.post(
        f'{BASE}/{config.INSTAGRAM_ACCOUNT_ID}/messages',
        json={
            'recipient': {'id': recipient_id},
            'message':   {'text': message},
        },
        headers={**_headers(), 'Content-Type': 'application/json'},
        params={'access_token': config.META_ACCESS_TOKEN},
    )
    result = res.json()
    return {'success': 'message_id' in result, 'error': result.get('error')}


def get_post_insights(post_id: str) -> dict:
    """Fetch engagement metrics for a published post."""
    res = requests.get(
        f'{BASE}/{post_id}/insights',
        params={
            'metric':       'impressions,reach,saved,video_views',
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    data = res.json()
    insights = {}
    for item in data.get('data', []):
        insights[item['name']] = item['values'][0]['value'] if item.get('values') else 0
    return insights


def get_comments(post_id: str) -> list:
    """Fetch comments on a post to monitor for booking intent."""
    res = requests.get(
        f'{BASE}/{post_id}/comments',
        params={
            'fields':       'text,from,id,timestamp',
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    return res.json().get('data', [])


def reply_to_comment(comment_id: str, reply_text: str) -> dict:
    """Reply to an Instagram comment."""
    res = requests.post(
        f'{BASE}/{comment_id}/replies',
        params={
            'message':      reply_text,
            'access_token': config.META_ACCESS_TOKEN,
        }
    )
    result = res.json()
    return {'success': 'id' in result, 'error': result.get('error')}
