"""
KayaSparsha Marketing Agent — Google Business Profile Poster
Uses Google My Business API to post updates, offers, and events.
"""
import requests
import json
import config

# Google My Business API base URL
GMB_BASE = 'https://mybusiness.googleapis.com/v4'


def _get_access_token() -> str:
    """
    Exchange refresh token for a short-lived access token.
    Requires GOOGLE_REFRESH_TOKEN, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET in config.
    """
    res = requests.post(
        'https://oauth2.googleapis.com/token',
        data={
            'grant_type':    'refresh_token',
            'refresh_token': config.GOOGLE_REFRESH_TOKEN,
            'client_id':     config.GOOGLE_CLIENT_ID,
            'client_secret': config.GOOGLE_CLIENT_SECRET,
        }
    )
    data = res.json()
    if 'access_token' not in data:
        raise RuntimeError(f'[GMB] Token refresh failed: {data}')
    return data['access_token']


def _headers() -> dict:
    return {
        'Authorization': f'Bearer {_get_access_token()}',
        'Content-Type':  'application/json',
    }


# ── Post to Google Business Profile ─────────────────────────────────────────

def create_local_post(
    summary: str,
    call_to_action_type: str = 'BOOK',
    call_to_action_url: str = 'https://kayasparshaclinic.com/contact#appointment',
    topic_type: str = 'STANDARD',
    media_url: str = None,
) -> dict:
    """
    Publish a Local Post to the Google Business Profile.

    topic_type: STANDARD | OFFER | EVENT | ALERT
    call_to_action_type: BOOK | CALL | LEARN_MORE | ORDER | SHOP | SIGN_UP | GET_OFFER
    """
    if not config.GOOGLE_LOCATION_NAME:
        return {'success': False, 'error': 'GOOGLE_LOCATION_NAME not configured'}

    body = {
        'languageCode':     'en-US',
        'summary':          summary,
        'callToAction': {
            'actionType': call_to_action_type,
            'url':        call_to_action_url,
        },
        'topicType': topic_type,
    }

    if media_url:
        body['media'] = [{
            'mediaFormat': 'PHOTO',
            'sourceUrl':   media_url,
        }]

    res = requests.post(
        f'{GMB_BASE}/{config.GOOGLE_LOCATION_NAME}/localPosts',
        json=body,
        headers=_headers(),
    )
    result = res.json()
    success = 'name' in result
    if success:
        print(f'[GMB] Post created: {result["name"]}')
    else:
        print(f'[GMB] Post failed: {result}')
    return {'success': success, 'post_name': result.get('name'), 'error': result.get('error')}


def create_offer_post(
    title: str,
    summary: str,
    coupon_code: str = None,
    redeem_url: str = 'https://kayasparshaclinic.com/contact#appointment',
) -> dict:
    """Create an OFFER type post — shows a tag badge on Maps."""
    if not config.GOOGLE_LOCATION_NAME:
        return {'success': False, 'error': 'GOOGLE_LOCATION_NAME not configured'}

    body = {
        'languageCode': 'en-US',
        'summary':      summary,
        'topicType':    'OFFER',
        'offer': {
            'title': title,
            'redeemOnlineUrl': redeem_url,
        },
        'callToAction': {
            'actionType': 'GET_OFFER',
            'url':        redeem_url,
        }
    }
    if coupon_code:
        body['offer']['couponCode'] = coupon_code

    res = requests.post(
        f'{GMB_BASE}/{config.GOOGLE_LOCATION_NAME}/localPosts',
        json=body,
        headers=_headers(),
    )
    result = res.json()
    return {'success': 'name' in result, 'post_name': result.get('name'), 'error': result.get('error')}


# ── Review management ────────────────────────────────────────────────────────

def list_reviews(page_size: int = 10) -> list[dict]:
    """Fetch recent Google reviews."""
    if not config.GOOGLE_LOCATION_NAME:
        return []
    res = requests.get(
        f'{GMB_BASE}/{config.GOOGLE_LOCATION_NAME}/reviews',
        params={'pageSize': page_size},
        headers=_headers(),
    )
    data = res.json()
    return data.get('reviews', [])


def reply_to_review(review_name: str, reply_text: str) -> dict:
    """Post a reply to a Google review."""
    res = requests.put(
        f'{GMB_BASE}/{review_name}/reply',
        json={'comment': reply_text},
        headers=_headers(),
    )
    result = res.json()
    return {'success': res.status_code == 200, 'result': result}


def process_unanswered_reviews(generate_fn) -> dict:
    """
    Fetch all unanswered reviews, generate replies with Claude, and post them.
    `generate_fn`: callable(review_text, star_rating) -> reply_str
    Returns summary dict.
    """
    reviews = list_reviews(page_size=20)
    stats = {'replied': 0, 'skipped': 0, 'errors': 0}

    for review in reviews:
        # Skip if already has a reply
        if review.get('reviewReply'):
            stats['skipped'] += 1
            continue

        review_text = review.get('comment', '(no comment)')
        rating_map = {'ONE': 1, 'TWO': 2, 'THREE': 3, 'FOUR': 4, 'FIVE': 5}
        stars = rating_map.get(review.get('starRating', 'FIVE'), 5)

        try:
            reply = generate_fn(review_text, stars)
            result = reply_to_review(review['name'], reply)
            if result['success']:
                stats['replied'] += 1
                print(f'[GMB] Replied to review: {review["name"]}')
            else:
                stats['errors'] += 1
        except Exception as e:
            print(f'[GMB] Error replying to review: {e}')
            stats['errors'] += 1

    return stats


# ── Business info & insights ─────────────────────────────────────────────────

def get_location_info() -> dict:
    """Fetch basic location / business info."""
    if not config.GOOGLE_LOCATION_NAME:
        return {}
    res = requests.get(
        f'{GMB_BASE}/{config.GOOGLE_LOCATION_NAME}',
        headers=_headers(),
    )
    return res.json()
