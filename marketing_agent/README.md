# KayaSparsha Marketing Agent

An autonomous AI-powered marketing agent for KayaSparsha Ayurvedic Clinic. It generates Ayurvedic content, posts to Instagram/Facebook/WhatsApp/Google automatically, captures leads, and tracks revenue back to each post — all with zero manual effort after setup.

---

## What it does

| Task | When | How |
|---|---|---|
| Generate 7-day content calendar | Every Sunday 9 AM | Claude generates captions, hashtags, DALL·E creates images |
| Post to Instagram + Facebook | Every day 8:30 AM | Meta Graph API |
| Post Instagram Story | Daily with main post | Portrait-format AI image |
| Google Business update | Mon / Wed / Fri | Google My Business API |
| WhatsApp broadcast | Every Tuesday 10 AM | WhatsApp Business API to opted-in patients |
| Reply to Instagram DMs | Real-time via webhook | Claude Haiku generates personalised reply |
| Reply to WhatsApp messages | Real-time via webhook | 3-step qualification flow → saves to clinic DB |
| Reply to booking-intent comments | Daily 6 PM | Scans comments, replies with WhatsApp CTA |
| Reply to Google reviews | Every Monday 9 AM | Claude generates warm personalised reply |
| Refresh engagement metrics | Daily 6 PM | Pulls impressions/reach/saves from Instagram |
| Weekly analytics report | Every Sunday 8 PM | Posts → Leads → Bookings → Revenue attribution |

---

## Folder structure

```
marketing_agent/
├── agent.py               ← Main orchestrator (run tasks manually here)
├── scheduler.py           ← APScheduler cron daemon (autonomous operation)
├── webhook_server.py      ← Flask server for incoming WhatsApp/IG DMs
├── content_generator.py   ← Claude-powered content generation
├── image_generator.py     ← DALL·E 3 image generation + upload
├── instagram_poster.py    ← Meta Graph API (Instagram + Facebook)
├── whatsapp_agent.py      ← WhatsApp Business API + lead qualification
├── google_business.py     ← Google Business Profile API
├── analytics.py           ← SQLite analytics: posts → leads → revenue
├── config.py              ← All config pulled from environment variables
├── templates/
│   └── clinic_knowledge.py  ← Clinic profile, seasonal context, hashtag sets
├── requirements.txt
├── .env.example           ← Copy to .env and fill in your keys
└── README.md
```

---

## Setup

### 1. Install dependencies

```bash
cd marketing_agent
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your real API keys
```

Keys you need:
- **Anthropic** — [console.anthropic.com](https://console.anthropic.com)
- **OpenAI** — [platform.openai.com](https://platform.openai.com)
- **Meta** — Meta Developer Portal (Instagram Business + WhatsApp Business App)
- **Google** — Google Cloud Console (My Business API, OAuth 2.0)

### 3. Set up Meta webhooks

In Meta Developer Portal:
1. Add `https://yourdomain.com/webhook` as webhook URL
2. Set Verify Token to match `WEBHOOK_VERIFY_TOKEN` in your `.env`
3. Subscribe to: `messages`, `messaging_postbacks`, `comments`

### 4. Set up WhatsApp templates

In Meta Business Suite, create these approved templates:
- `kaya_wellness_weekly` — weekly wellness tip broadcast (body parameter: tip text)

### 5. Initialise analytics database

```bash
python -c "import analytics; analytics.init_db(); print('DB ready')"
```

---

## Running

### Manual commands

```bash
# Generate this week's content calendar
python agent.py run_weekly

# Post today's content right now
python agent.py run_daily

# Send WhatsApp broadcast
python agent.py send_broadcast

# Reply to unanswered Google reviews
python agent.py reply_reviews

# Print weekly analytics report
python agent.py weekly_report
```

### Autonomous mode (recommended)

Run two processes in parallel:

**Process 1 — Scheduler (cron jobs)**
```bash
python scheduler.py
```

**Process 2 — Webhook server (real-time DM replies)**
```bash
python webhook_server.py
```

### Production deployment (Render / Railway / VPS)

Create two services:
1. `scheduler` — `python scheduler.py`
2. `webhooks` — `gunicorn webhook_server:app --bind 0.0.0.0:5001`

Set all `.env` variables as environment variables in your hosting dashboard.

The webhook server must be publicly reachable (HTTPS) for Meta to deliver messages.

---

## How revenue is tracked

```
Instagram Post
    ↓  (webhook fires when someone DMs "interested")
Lead saved to clinic DB  (via /api/public/appointments)
    ↓  (receptionist marks appointment as confirmed)
Conversion recorded in analytics DB
    ↓  (revenue propagated back to originating post)
Weekly report shows: post → leads → bookings → ₹ revenue
```

Every piece of content is linked to the revenue it generates. The agent reads this data every Sunday and automatically increases frequency of content pillars and treatments that generate the most bookings.

---

## Customising content

Edit `templates/clinic_knowledge.py` to:
- Update `CLINIC_PROFILE` with new treatments or doctor bio
- Update `SEASONAL_CONTEXT` for upcoming festivals / seasons
- Add / remove entries in `CONTENT_PILLARS`
- Update `HASHTAG_SETS` with better-performing tags

---

## Cost estimate (monthly)

| Service | Usage | Est. cost |
|---|---|---|
| Claude Opus (weekly batch) | ~4 calls/month | ~$0.50 |
| Claude Haiku (DM replies, stories) | ~300 calls/month | ~$0.15 |
| DALL·E 3 (30 images/month) | 30 × $0.04 | ~$1.20 |
| Meta API | Free | $0 |
| Google My Business API | Free | $0 |
| **Total** | | **~$2/month** |

All revenue from organic content — ₹0 ad spend.
