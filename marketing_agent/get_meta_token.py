"""
KayaSparsha — Meta Token Refresh Helper
Guides you through getting a fresh permanent Page Access Token.

Run: python get_meta_token.py
"""
import os
import sys
import requests
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / '.env')

APP_ID     = os.environ.get('META_APP_ID', '')
APP_SECRET = os.environ.get('META_APP_SECRET', '') or os.environ.get('WHATSAPP_APP_SECRET', '')
ENV_PATH   = Path(__file__).parent / '.env'

print('\n🌿 KayaSparsha — Meta Access Token Refresh')
print('=' * 50)

# ── Step 0: Check we have App ID and Secret ───────────────────────────────────
if not APP_ID:
    APP_ID = input('\nEnter your Meta App ID (from developers.facebook.com → your app → Settings → Basic):\n> ').strip()

if not APP_SECRET:
    APP_SECRET = input('\nEnter your Meta App Secret (same page, click "Show" next to App Secret):\n> ').strip()

if not APP_ID or not APP_SECRET:
    print('\n✗ App ID and App Secret are required. Find them at:')
    print('  https://developers.facebook.com → Your App → Settings → Basic')
    sys.exit(1)

# ── Step 1: Open Graph API Explorer ──────────────────────────────────────────
print(f'\n📋 STEP 1 — Open this URL in your browser:')
print(f'\n  https://developers.facebook.com/tools/explorer/?app_id={APP_ID}')
print(f'\nIn the Explorer:')
print(f'  1. Make sure "{APP_ID}" is selected as your app (top right dropdown)')
print(f'  2. Click "Generate Access Token"')
print(f'  3. Check these permissions:')
print(f'       ✓ pages_show_list')
print(f'       ✓ pages_read_engagement')
print(f'       ✓ pages_manage_posts')
print(f'       ✓ instagram_basic')
print(f'       ✓ instagram_content_publish')
print(f'       ✓ instagram_manage_comments')
print(f'       ✓ instagram_manage_messages')
print(f'  4. Click "Generate Access Token" → Log in → Allow')
print(f'  5. Copy the token shown in the "Access Token" field')

short_lived_token = input('\nPaste the short-lived token here:\n> ').strip()
if not short_lived_token:
    print('✗ No token entered. Exiting.')
    sys.exit(1)

# ── Step 2: Exchange for long-lived token ─────────────────────────────────────
print('\n⏳ Exchanging for long-lived token (60 days)...')
r = requests.get(
    'https://graph.facebook.com/v21.0/oauth/access_token',
    params={
        'grant_type':        'fb_exchange_token',
        'client_id':         APP_ID,
        'client_secret':     APP_SECRET,
        'fb_exchange_token': short_lived_token,
    }
)
data = r.json()
if 'error' in data:
    print(f'\n✗ Exchange failed: {data["error"]["message"]}')
    print('  → Check your App ID and App Secret are correct.')
    sys.exit(1)

long_lived_user_token = data['access_token']
expires_in = data.get('expires_in', '?')
print(f'✓ Long-lived user token obtained (expires in {expires_in}s ≈ 60 days)')

# ── Step 3: Get Page Access Token (never expires!) ────────────────────────────
print('\n⏳ Fetching your Facebook Pages...')
r2 = requests.get(
    'https://graph.facebook.com/v21.0/me/accounts',
    params={'access_token': long_lived_user_token, 'fields': 'id,name,access_token'}
)
pages_data = r2.json()
if 'error' in pages_data:
    print(f'\n✗ Could not fetch pages: {pages_data["error"]["message"]}')
    sys.exit(1)

pages = pages_data.get('data', [])
if not pages:
    print('\n✗ No Facebook Pages found for this account.')
    print('  → Make sure you are logged in as the admin of your Facebook Page.')
    sys.exit(1)

print(f'\nFound {len(pages)} page(s):')
for i, page in enumerate(pages):
    print(f'  [{i}] {page["name"]} (ID: {page["id"]})')

if len(pages) == 1:
    chosen = pages[0]
else:
    idx = input('\nEnter the number of your KayaSparsha page: ').strip()
    chosen = pages[int(idx)]

page_token  = chosen['access_token']
page_name   = chosen['name']
page_id     = chosen['id']

print(f'\n✓ Got permanent Page Access Token for: {page_name} (ID: {page_id})')

# ── Step 4: Verify the token works ───────────────────────────────────────────
print('\n⏳ Verifying token...')
r3 = requests.get(
    'https://graph.facebook.com/v21.0/me',
    params={'access_token': page_token, 'fields': 'id,name'}
)
verify = r3.json()
if 'error' in verify:
    print(f'✗ Token verification failed: {verify["error"]["message"]}')
    sys.exit(1)
print(f'✓ Token verified! Authenticated as: {verify.get("name")} (ID: {verify.get("id")})')

# ── Step 5: Write to .env ─────────────────────────────────────────────────────
print(f'\n⏳ Updating .env file...')
env_text = ENV_PATH.read_text() if ENV_PATH.exists() else ''

def update_env_key(text, key, value):
    pattern = rf'^{re.escape(key)}=.*$'
    replacement = f'{key}={value}'
    if re.search(pattern, text, re.MULTILINE):
        return re.sub(pattern, replacement, text, flags=re.MULTILINE)
    return text + f'\n{replacement}'

env_text = update_env_key(env_text, 'META_ACCESS_TOKEN', page_token)
if APP_ID:
    env_text = update_env_key(env_text, 'META_APP_ID', APP_ID)
if APP_SECRET:
    env_text = update_env_key(env_text, 'META_APP_SECRET', APP_SECRET)

ENV_PATH.write_text(env_text)
print(f'✓ .env updated with fresh token')

# ── Done ──────────────────────────────────────────────────────────────────────
print(f"""
{'=' * 50}
✅  ALL DONE! Your Meta token is refreshed.

Page:     {page_name}
Page ID:  {page_id}

This Page Access Token never expires (permanent).
You only need to run this again if you revoke the app.

Now run your pipeline:
  python orchestrator.py run --dry-run    (test without posting)
  python orchestrator.py run              (full run + post)
{'=' * 50}
""")
