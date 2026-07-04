"""
KayaSparsha Marketing Agent — Configuration
All secrets loaded from environment variables. Never hardcode keys.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the marketing_agent/ folder (or parent if not found)
_env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=_env_path)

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
DOCTOR_NAME   = 'Dr. Shruthi Shetty'
DOCTOR_QUAL   = 'BAMS, MD'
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
# Priority: Cloudinary → imgbb → tmpfiles.org (fallback, 1h expiry)
CLOUDINARY_URL    = os.environ.get('CLOUDINARY_URL', '')      # cloudinary://api_key:api_secret@cloud_name
IMGBB_API_KEY     = os.environ.get('IMGBB_API_KEY', '')       # free at imgbb.com/api
IMAGE_UPLOAD_DIR  = os.environ.get('IMAGE_UPLOAD_DIR', '/tmp/kaya_images')

# ── Analytics DB ─────────────────────────────────────────────────────────────
ANALYTICS_DB_PATH = os.environ.get('ANALYTICS_DB_PATH', 'marketing_analytics.db')

# ── Multi-agent orchestrator settings ────────────────────────────────────────
# Optional Serper.dev API key for higher-quality web search results
# Get a free key at https://serper.dev  ($5 for 2500 searches)
SERPER_API_KEY = os.environ.get('SERPER_API_KEY', '')

# How many hours between autonomous research runs (default: run with daily posts)
RESEARCH_INTERVAL_HOURS = int(os.environ.get('RESEARCH_INTERVAL_HOURS', '24'))

# Set to False to skip MP4/GIF Reel generation (saves time if video not needed)
VIDEO_GENERATION_ENABLED = os.environ.get('VIDEO_GENERATION_ENABLED', 'true').lower() == 'true'

# Pipeline database (separate from analytics so they don't interfere)
PIPELINE_DB_PATH = os.environ.get('PIPELINE_DB_PATH', 'pipeline.db')
