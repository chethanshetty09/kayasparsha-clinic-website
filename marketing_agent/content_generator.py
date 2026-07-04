"""
KayaSparsha Marketing Agent — Content Generator
Uses Claude API to generate all marketing content.
"""
import anthropic
import json
import re
import random
from datetime import datetime
from templates.clinic_knowledge import (
    CLINIC_PROFILE, SEASONAL_CONTEXT, CONTENT_PILLARS, HASHTAG_SETS
)
import config

client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def _parse_json_response(text: str) -> dict | list:
    """
    Robustly extract and parse JSON from a Claude response.
    Strips markdown code fences, leading/trailing junk, etc.
    Raises: ValueError if JSON cannot be parsed after cleanup.
    """
    # Remove markdown code fences (```json ... ``` or ``` ... ```)
    text = re.sub(r'^```(?:json)?\s*', '', text.strip(), flags=re.IGNORECASE)
    text = re.sub(r'\s*```$', '', text.strip())
    text = text.strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to extract the first JSON object or array
    match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', text)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    raise ValueError(f'Could not parse JSON from response: {text[:300]}')


def _season_context() -> str:
    month = datetime.now().month
    return SEASONAL_CONTEXT.get(month, '')


def _pick_pillars(n: int = 2) -> list[str]:
    """Pick n content pillars, weighted toward high-converting ones."""
    weighted = (
        ['tip'] * 3 +
        ['treatment'] * 3 +
        ['education'] * 2 +
        ['testimonial'] * 2 +
        ['seasonal'] * 2 +
        ['myth_busting'] * 1 +
        ['doctor_insight'] * 1 +
        ['awareness'] * 2 +
        ['promotion'] * 1
    )
    return random.sample(weighted, k=n)


def generate_instagram_post(
    pillar: str = None,
    treatment: str = None,
    extra_context: str = ''
) -> dict:
    """
    Generate a complete Instagram post.
    Returns: { caption, hashtags, image_prompt, pillar, treatment }
    """
    if not pillar:
        pillar = random.choice(CONTENT_PILLARS)

    season = _season_context()

    prompt = f"""You are the social media manager for {config.CLINIC_NAME},
an authentic Ayurvedic clinic in {config.CLINIC_CITY}.

CLINIC KNOWLEDGE:
{CLINIC_PROFILE}

CURRENT SEASON CONTEXT:
{season}

YOUR TASK:
Generate ONE Instagram post with content pillar: **{pillar}**
{f'Focus on treatment: {treatment}' if treatment else ''}
{extra_context}

OUTPUT FORMAT (return valid JSON only, no markdown):
{{
  "caption": "Full Instagram caption (150–250 words). Hook in first line. Educational body. Warm CTA at end. Use line breaks for readability. Use 1–2 relevant emojis per paragraph. End with 'DM us to book' or 'Book your session — link in bio'.",
  "hashtags": "20–25 hashtags as a single string, mix of niche and broad",
  "image_prompt": "Detailed DALL·E 3 prompt for a photorealistic clinic/Ayurveda image. Style: warm, natural light, earthy tones, Kerala aesthetic, no text in image.",
  "image_alt": "Short accessible alt text for the image",
  "pillar": "{pillar}",
  "treatment": "{treatment or 'general'}"
}}

CAPTION RULES:
- First line must be a hook (question, bold statement, or surprising fact)
- Do NOT mention specific prices
- Always mention {config.CLINIC_CITY} location naturally
- Warm and genuine, not corporate
- End with ONE clear call to action"""

    response = client.messages.create(
        model='claude-opus-4-6',
        max_tokens=1200,
        messages=[{'role': 'user', 'content': prompt}]
    )

    text = response.content[0].text.strip()
    try:
        data = _parse_json_response(text)
    except ValueError as e:
        raise RuntimeError(f'generate_instagram_post: Claude returned invalid JSON — {e}')

    # Append location + handle hashtags
    location_tags = '#Kengeri #BangaloreWellness #KayaSparsha'
    if location_tags not in data['hashtags']:
        data['hashtags'] = data['hashtags'] + ' ' + location_tags

    return data


def generate_weekly_batch(treatments: list[str] = None) -> list[dict]:
    """
    Generate a full week's Instagram content in one call (cost-efficient).
    Returns list of 7 post dicts (one per day).
    """
    season = _season_context()
    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    if not treatments:
        treatments = [
            'Ayurvedic Consultation', 'Abhyanga', 'Shirodhara',
            'Panchakarma', 'Njavarakizhi', 'Kati Basti', 'Nasyam'
        ]

    prompt = f"""You are the social media manager for {config.CLINIC_NAME}.

CLINIC KNOWLEDGE:
{CLINIC_PROFILE}

CURRENT SEASON: {season}

Generate a full 7-day Instagram content calendar for this week.
Each day should cover a different angle / content pillar.

Day assignments:
- Monday: Educational (treatment deep-dive)
- Tuesday: Wellness tip (quick, shareable)
- Wednesday: Patient story / testimonial (anonymised, "A patient came to us with...")
- Thursday: Myth-busting or FAQ
- Friday: Treatment spotlight with CTA
- Saturday: Behind-the-scenes / doctor insight
- Sunday: Seasonal / motivational wellness reminder

Return a JSON array of 7 objects. Each object:
{{
  "day": "Monday",
  "pillar": "education",
  "treatment": "treatment name or null",
  "caption": "Full caption (150–220 words). Hook → body → CTA. Line breaks. 1-2 emojis per para.",
  "hashtags": "20–25 relevant hashtags",
  "image_prompt": "Detailed DALL·E 3 prompt. Warm, natural light, earthy Kerala Ayurveda aesthetic. No text overlay.",
  "image_alt": "Short alt text"
}}

Rules: no prices, always warm tone, location {config.CLINIC_CITY} mentioned naturally, end each caption with DM/WhatsApp CTA."""

    response = client.messages.create(
        model='claude-opus-4-6',
        max_tokens=6000,
        messages=[{'role': 'user', 'content': prompt}]
    )

    text = response.content[0].text.strip()
    try:
        posts = _parse_json_response(text)
    except ValueError as e:
        raise RuntimeError(f'generate_weekly_batch: Claude returned invalid JSON — {e}')
    return posts


def generate_story(treatment: str = None) -> dict:
    """Generate an Instagram Story script (text overlay + background description)."""
    season = _season_context()
    prompt = f"""Generate a short Instagram Story for {config.CLINIC_NAME}.

Context: {season}
{f'Treatment focus: {treatment}' if treatment else ''}

Return JSON:
{{
  "slide_1": "Opening hook text (max 10 words, bold statement or question)",
  "slide_2": "Key benefit / educational point (max 25 words)",
  "slide_3": "Call to action (max 12 words, include 'DM us' or 'Book now')",
  "background_desc": "Brief description of background visual to use (no text, warm Ayurveda aesthetic)",
  "sticker_suggestion": "Relevant emoji sticker to add (e.g. 🌿, 💧, 🔥)"
}}"""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',   # cheaper for simpler tasks
        max_tokens=400,
        messages=[{'role': 'user', 'content': prompt}]
    )
    text = response.content[0].text.strip()
    return _parse_json_response(text)


def generate_whatsapp_broadcast(topic: str = None) -> dict:
    """
    Generate a WhatsApp broadcast message for opted-in patients.
    Returns: { message, topic, emoji_opener }
    """
    season = _season_context()
    prompt = f"""Write a WhatsApp broadcast message from {config.CLINIC_NAME}.

Context: {season}
{f'Topic: {topic}' if topic else 'Pick the most seasonally relevant wellness topic.'}

RULES:
- WhatsApp-friendly formatting (bold with *asterisks*, line breaks)
- Conversational, like a message from a caring doctor
- 100–150 words maximum
- End with a soft CTA: "Reply YES to book a session" or "Send us a message to know more"
- Include clinic name at end: *– Team KayaSparsha, {config.CLINIC_CITY}*
- NO prices

Return JSON:
{{
  "topic": "Topic chosen",
  "opener_emoji": "1-2 emojis for the opening",
  "message": "Full WhatsApp message with *bold* formatting and line breaks",
  "cta_keyword": "YES or BOOK or INFO — the keyword patient should reply with"
}}"""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=600,
        messages=[{'role': 'user', 'content': prompt}]
    )
    text = response.content[0].text.strip()
    return _parse_json_response(text)


def generate_whatsapp_dm_reply(incoming_message: str, patient_context: dict = None) -> str:
    """
    Generate a personalised DM reply to an incoming WhatsApp/Instagram message.
    Used by the lead capture bot.
    """
    context_str = ''
    if patient_context:
        context_str = f"\nKnown about this person: {json.dumps(patient_context)}"

    prompt = f"""You are the receptionist at {config.CLINIC_NAME}.
A potential patient just sent this message: "{incoming_message}"
{context_str}

CLINIC INFO:
{CLINIC_PROFILE}

Write a warm, helpful WhatsApp reply that:
1. Acknowledges their concern / question
2. Briefly explains how Ayurveda / the clinic can help
3. Asks ONE qualifying question (e.g. their main health concern, or preferred appointment day)
4. Stays under 120 words
5. Ends warmly: "Looking forward to welcoming you to KayaSparsha 🌿"

Return ONLY the message text, no JSON wrapper."""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=300,
        messages=[{'role': 'user', 'content': prompt}]
    )
    return response.content[0].text.strip()


def generate_google_business_post(post_type: str = 'STANDARD') -> dict:
    """Generate a Google Business Profile post."""
    season = _season_context()
    prompt = f"""Write a Google Business Profile post for {config.CLINIC_NAME}.

Context: {season}
Post type: {post_type} (STANDARD = update, OFFER = promotion, EVENT = event)

Return JSON:
{{
  "summary": "Post text (150–300 characters for standard, up to 1500 for events)",
  "call_to_action_type": "BOOK / CALL / LEARN_MORE",
  "call_to_action_url": "https://kayasparshaclinic.com/contact#appointment",
  "topic": "Brief topic label"
}}

No prices. Focus on value and seasonal relevance. Professional but warm."""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=400,
        messages=[{'role': 'user', 'content': prompt}]
    )
    text = response.content[0].text.strip()
    return _parse_json_response(text)


def generate_review_response(review_text: str, star_rating: int) -> str:
    """Generate a personalised response to a Google review."""
    prompt = f"""You are the owner of {config.CLINIC_NAME}.
A patient left this {star_rating}-star Google review:
"{review_text}"

Write a warm, genuine response (60–100 words) that:
- Thanks them by name if name visible, otherwise "Dear patient"
- If 4–5 stars: express gratitude, reinforce the treatment mentioned
- If 1–3 stars: apologise sincerely, offer to resolve, provide contact (9606209376)
- Always end with an invitation to return
- Sign off: "– Dr. Shruthi Shetty & Team KayaSparsha"

Return ONLY the response text."""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=200,
        messages=[{'role': 'user', 'content': prompt}]
    )
    return response.content[0].text.strip()


def classify_lead_intent(message: str) -> dict:
    """
    Classify an incoming DM/comment to determine lead quality and intent.
    Returns: { intent, score, health_concern, suggested_treatment, is_spam }
    """
    prompt = f"""Classify this incoming message from someone who contacted {config.CLINIC_NAME}:
"{message}"

Return JSON:
{{
  "intent": "booking_intent / price_inquiry / health_question / general_inquiry / spam / other",
  "score": "hot / warm / cold",
  "health_concern": "extracted health concern or null",
  "suggested_treatment": "most relevant treatment from clinic menu or null",
  "is_spam": false,
  "urgency": "urgent / normal / low"
}}

hot = ready to book now, warm = interested but not ready, cold = just browsing"""

    response = client.messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=200,
        messages=[{'role': 'user', 'content': prompt}]
    )
    text = response.content[0].text.strip()
    return _parse_json_response(text)
