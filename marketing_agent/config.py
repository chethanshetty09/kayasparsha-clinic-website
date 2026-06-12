"""
KayaSparsha Marketing Agent — Configuration
All secrets loaded from environment variables. Never hardcode keys.
"""
import os

# ── Anthropic ────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY   = os.environ.get('ANTHROPIC_API_KEY', '')

# ── OpenAI (DALL·E image generation) ────────────────────────────────────────
OPENAI_API_KEY      = os.environ.get('OPENAI_API_KEY', '')

# ── Meta / Instagram ─────────────────────────────────────────────────────────
META_ACCESS_TOKEN       = os.environ.get('META_ACCESS_TOKEN', '')          # long-lived page token
INSTAGRAM_ACCOUNT_ID    = os.environ.get('INSTAGRAM_ACCOUNT_ID', '')       # numeric IG business account ID
FACEBOOK_PAGE_ID        = os.environ.get('FACEBOOK_PAGE_ID', '')

# ── WhatsApp Business ────────────────────────────────────────────────────────
WHATSAPP_PHONE_NUMBER_ID = os.environ.get('WHATSAPP_PHONE_NUMBER_ID', '')  # from Meta dashboard
WHATSAPP_ACCESS_TOKEN    = os.environ.get('WHATSAPP_ACCESS_TOKEN', '')
WHATSAPP_APP_SECRET      = os.environ.get('WHATSAPP_APP_SECRET', '')       # for webhook signature verification
WHATSAPP_WEBHOOK_VERIFY_TOKEN = os.environ.get('WHATSAPP_WEBHOOK_VERIFY_TOKEN', 'kayasparsha_verify_2025')
WEBHOOK_VERIFY_TOKEN     = os.environ.get('WEBHOOK_VERIFY_TOKEN', 'kayasparsha_verify_2025')

# ── Google Business Profile ──────────────────────────────────────────────────
GOOGLE_CLIENT_ID       = os.environ.get('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET   = os.environ.get('GOOGLE_CLIENT_SECRET', '')
GOOGLE_REFRESH_TOKEN   = os.environ.get('GOOGLE_REFRESH_TOKEN', '')
GOOGLE_BUSINESS_ACCOUNT_ID  = os.environ.get('GOOGLE_BUSINESS_ACCOUNT_ID', '')
GOOGLE_BUSINESS_LOCATION_ID = os.environ.get('GOOGLE_BUSINESS_LOCATION_ID', '')
# Full resource name: accounts/{accountId}/locations/{locationId}
GOOGLE_LOCATION_NAME = os.environ.get(
    'GOOGLE_LOCATION_NAME',
    f'accounts/{os.environ.get("GOOGLE_BUSINESS_ACCOUNT_ID","")}/locations/{os.environ.get("GOOGLE_BUSINESS_LOCATION_ID","")}'
)

# ── Clinic backend ───────────────────────────────────────────────────────────
CLINIC_API_URL    = os.environ.get('CLINIC_API_URL', 'https://kayasparshaclinic.com/api')
CLINIC_API_TOKEN  = os.environ.get('CLINIC_API_TOKEN', '')   # admin JWT token for backend calls
CLINIC_WA_NUMBER  = os.environ.get('CLINIC_WA_NUMBER', '919606209376')

# ── Clinic identity (used in prompts) ────────────────────────────────────────
CLINIC_NAME   = 'KayaSparsha Ayurvedic Wellness'
CLINIC_CITY   = 'Kengeri, Bangalore'
DOCTOR_NAME   = 'Dr. Kavya'   # update with real doctor name
DOCTOR_QUAL   = 'BAMS'
CLINIC_IG_HANDLE = '@kayasparsha_wellness'

# ── Posting schedule ─────────────────────────────────────────────────────────
# Times are IST (UTC+5:30). Cron expressions use UTC internally.
SCHEDULE = {
    'morning_post':    '08:00',   # treatment spotlight / tip
    'evening_post':    '19:30',   # engagement / story
    'whatsapp_weekly': 'Wednesday 10:00',   # wellness Wednesday broadcast
    'google_post':     'Monday 09:00',
    'analytics_report': 'Sunday 20:00',
}

# How many posts to generate per run (batched for efficiency)
POSTS_PER_BATCH = 3   # generate Mon/Wed/Fri content in one Claude call on Sunday

# ── Image hosting ────────────────────────────────────────────────────────────
# Instagram requires a public URL for image uploads.
# Store generated images on S3 / Cloudflare R2 / or serve from clinic domain.
IMAGE_BUCKET_URL  = os.environ.get('IMAGE_BUCKET_URL', '')    # e.g. https://assets.kayasparsha.com
IMAGE_UPLOAD_DIR  = os.environ.get('IMAGE_UPLOAD_DIR', '/tmp/kaya_images')

# ── Analytics DB ─────────────────────────────────────────────────────────────
ANALYTICS_DB_PATH = os.environ.get('ANALYTICS_DB_PATH', 'marketing_analytics.db')
