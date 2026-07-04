"""
KayaSparsha — Content Agent
Reads a research brief and uses Claude to write platform-specific content:
  - Instagram caption + hashtags
  - Facebook post
  - Instagram Story text
  - WhatsApp broadcast message
"""
import json
import re

import anthropic

import config
import pipeline_db as db
from agents.base_agent import BaseAgent


# ── Dr. Kavya's brand voice — used in every prompt ───────────────────────────
#
# This is the single most important thing that controls content quality.
# It defines WHO is writing, HOW they speak, and what NEVER to do.

VOICE_GUIDE = """
DR. KAVYA'S VOICE — READ THIS BEFORE WRITING ANYTHING:

Who she is:
Dr. Kavya is a genuine BAMS doctor who runs a small Ayurvedic clinic in Kengeri, Bangalore.
She is warm, direct, and knowledgeable — like a trusted friend who happens to be a doctor.
She writes from real clinical experience, not from a marketing textbook.

How she writes:
- Conversational and specific. She references things she actually sees in her clinic.
- She gives one clear, actionable insight — not five vague bullet points.
- She talks TO the reader, not AT them.
- She uses Ayurvedic terms naturally (not every term needs a bracket explanation).
- She occasionally mentions a real patient scenario (anonymised): "A patient came in last week..."
- She is honest — she doesn't oversell treatments or promise miracles.

HARD RULES — violating any of these means the content is rejected:
✗ NO generic openers like "Feeling stressed?" or "Did you know?" or "Are you struggling with?"
✗ NO excessive emojis — maximum 2-3 per post, only where they add meaning
✗ NO bullet points using arrows (→) or special characters (✦ ✓ ◆)
✗ NO bracket explanations after every term: write "digestive fire" not "Agni (digestive fire)"
✗ NO clichés: "ancient wisdom", "transform your life", "thrive don't just survive", "holistic journey"
✗ NO repeating the same tip across all platforms — each platform gets a DIFFERENT angle
✗ NO "Hello Friend" or "Dear Wellness Seeker" — WhatsApp should feel personal
✗ NO overly long posts — Instagram max 180 words, Facebook max 220 words, WhatsApp max 80 words

GOOD CONTENT sounds like this:
"Just saw my third patient this week with joint pain flaring up in the rains. It happens every year.
The body genuinely struggles when humidity rises — joints feel it first, then digestion follows.
Most of them just needed two weeks of warm sesame oil massage and a lighter diet.
Nothing complicated. If your knees or back have been talking to you since the rains started,
come in for a quick assessment. Sometimes a small adjustment is all it takes."

BAD CONTENT sounds like this:
"🌿 Are you feeling the monsoon blues? ☔ Ayurveda's ancient wisdom has the answer!
✦ Boost your Agni (digestive fire)
✦ Balance your Vata dosha
✦ Rejuvenate with Panchakarma
Book now to transform your wellness journey! 🌿✨"
"""


class ContentAgent(BaseAgent):

    def __init__(self):
        super().__init__('Content Agent')
        self._client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(self, run_id: int, brief: dict) -> dict:
        """
        Generate platform-specific content from the research brief.
        Returns { content_ids: [...], items: [...] }.
        """
        brief_id = brief.get('brief_id', 0)
        topic    = brief.get('topic', 'Ayurvedic Wellness')

        self._running(f'Writing content for: {topic[:50]}')
        db.log_agent(run_id, 'content', f'Content writing started — topic: {topic}')

        try:
            # ── Instagram ─────────────────────────────────────────────────────
            self._running('Writing Instagram caption...')
            ig_item = self._write_instagram(brief)
            db.log_agent(run_id, 'content', f'Instagram caption: {len(ig_item["caption"])} chars')

            # ── Facebook ──────────────────────────────────────────────────────
            self._running('Writing Facebook post...')
            fb_item = self._write_facebook(brief)
            db.log_agent(run_id, 'content', 'Facebook post written')

            # ── Story ─────────────────────────────────────────────────────────
            self._running('Writing Instagram Story...')
            story_item = self._write_story(brief)
            db.log_agent(run_id, 'content', 'Story written')

            # ── WhatsApp ──────────────────────────────────────────────────────
            self._running('Writing WhatsApp broadcast...')
            wa_item = self._write_whatsapp(brief)
            db.log_agent(run_id, 'content', 'WhatsApp message written')

            # ── Image prompts ─────────────────────────────────────────────────
            self._running('Writing image prompts...')
            image_prompts = self._write_image_prompts(brief)
            db.log_agent(run_id, 'content', f'{len(image_prompts)} image prompts generated')

            # ── Save ──────────────────────────────────────────────────────────
            items       = [ig_item, fb_item, story_item, wa_item]
            content_ids = db.save_content(run_id, brief_id, items)
            ig_item['image_prompts'] = image_prompts

            self._done(ig_item['caption'][:120])
            db.log_agent(run_id, 'content', 'All content saved to pipeline_db')

            return {
                'content_ids':   content_ids,
                'items':         items,
                'image_prompts': image_prompts,
                'ig_item':       ig_item,
            }

        except Exception as exc:
            db.log_agent(run_id, 'content', f'Content generation failed: {exc}', 'error')
            self._fail(exc)
            raise

    # ── Instagram ─────────────────────────────────────────────────────────────

    def _write_instagram(self, brief: dict) -> dict:
        topic        = brief.get('topic', '')
        summary      = brief.get('summary', '')
        key_points   = brief.get('key_points', [])
        season_tip   = brief.get('season_tip', '')
        angle        = brief.get('content_angle', '')
        audience     = brief.get('target_audience', '')
        hashtags_raw = ' '.join(brief.get('trending_tags', []))

        prompt = f"""{VOICE_GUIDE}

Now write ONE Instagram caption for {config.CLINIC_NAME} about:

TOPIC: {topic}
CORE INSIGHT: {summary}
KEY POINTS TO WORK FROM (pick the most interesting 1-2, not all):
{chr(10).join(f'- {p}' for p in key_points)}
SEASONAL TIP: {season_tip}
AUDIENCE: {audience}
EMOTIONAL ANGLE: {angle}

CAPTION REQUIREMENTS:
- Open with a specific observation or scenario — NOT a question, NOT a wellness cliché
- 130-180 words total (this is firm — count carefully)
- Write in Dr. Kavya's voice: warm, clinical, real
- Mention one genuine clinical observation or patient scenario
- Give one concrete, specific thing the reader can do TODAY
- End with a soft, natural CTA — not "Book now!" — something like "Come in and we'll take a look" or "DM us if this sounds familiar"
- Mention the clinic name and Dr. Kavya naturally once each
- Location: Kengeri, Bangalore

HASHTAGS (separate section):
18-20 hashtags. Mix local (#AyurvedaKengeri #KengeriBangalore), treatment-specific, and broad wellness tags.
Always include: #KayaSparsha #AyurvedaBangalore #DrKavya
Include from brief: {hashtags_raw}

OUTPUT — valid JSON only, no markdown:
{{
  "caption": "Full caption text with real line breaks (use \\n)",
  "hashtags": "#tag1 #tag2 ...",
  "cta": "Short text for image overlay (5-7 words max)",
  "platform": "instagram"
}}"""

        resp = self._client.messages.create(
            model='claude-opus-4-5',
            max_tokens=1000,
            messages=[{'role': 'user', 'content': prompt}],
        )
        return self._parse_json(resp.content[0].text)

    # ── Facebook ──────────────────────────────────────────────────────────────

    def _write_facebook(self, brief: dict) -> dict:
        topic      = brief.get('topic', '')
        summary    = brief.get('summary', '')
        key_points = brief.get('key_points', [])
        season_tip = brief.get('season_tip', '')

        prompt = f"""{VOICE_GUIDE}

Write a Facebook post for {config.CLINIC_NAME} about:

TOPIC: {topic}
INSIGHT: {summary}
KEY POINTS: {', '.join(key_points[:2])}
SEASONAL TIP: {season_tip}

FACEBOOK IS DIFFERENT FROM INSTAGRAM:
- Facebook audience is slightly older, reads more carefully
- Can be a bit longer: 180-220 words
- Structure: 1 strong opening paragraph → 1 practical insight paragraph → CTA
- No bullet lists — write in flowing paragraphs
- Include phone number (+91 96062 09376) and website (kayasparshaclinic.com) naturally in the CTA
- IMPORTANT: The angle must be DIFFERENT from Instagram — focus on education and trust, not story

5-8 hashtags only (Facebook doesn't benefit from more).

OUTPUT — valid JSON only:
{{
  "caption": "Full post text (\\n for line breaks)",
  "hashtags": "#tag1 #tag2 ...",
  "cta": "Book a consultation",
  "platform": "facebook"
}}"""

        resp = self._client.messages.create(
            model='claude-sonnet-4-5',
            max_tokens=700,
            messages=[{'role': 'user', 'content': prompt}],
        )
        return self._parse_json(resp.content[0].text)

    # ── Instagram Story ───────────────────────────────────────────────────────

    def _write_story(self, brief: dict) -> dict:
        topic = brief.get('topic', '')
        angle = brief.get('content_angle', '')
        tip   = brief.get('season_tip', '')

        prompt = f"""{VOICE_GUIDE}

Write Instagram Story TEXT OVERLAY for {config.CLINIC_NAME}.

Topic: {topic}
Angle: {angle}
Tip: {tip}

Story text rules:
- Exactly 4 lines of text — each line 3-6 words
- Line 1: a bold statement or truth (not a question, not a cliché)
- Lines 2-3: two quick, specific facts or benefits
- Line 4: a calm, natural CTA (e.g. "DM us to know more" or "Link in bio")
- Maximum 1 emoji in the whole story, used sparingly
- Should feel like something a real doctor would write on a whiteboard

GOOD EXAMPLE:
"Monsoon weakens your digestion.
Warm meals protect your gut.
Oil massage every morning helps.
Drop us a message. 🌿"

BAD EXAMPLE:
"Feeling heavy this monsoon? 🌧️
✓ Boost immunity naturally 💪
✓ Deep Ayurvedic detox ✨
Swipe up to transform! 🚀"

OUTPUT — valid JSON only:
{{
  "caption": "Line1\\nLine2\\nLine3\\nLine4",
  "hashtags": "",
  "cta": "DM us to know more",
  "platform": "story"
}}"""

        resp = self._client.messages.create(
            model='claude-haiku-4-5-20251001',
            max_tokens=200,
            messages=[{'role': 'user', 'content': prompt}],
        )
        return self._parse_json(resp.content[0].text)

    # ── WhatsApp ──────────────────────────────────────────────────────────────

    def _write_whatsapp(self, brief: dict) -> dict:
        topic      = brief.get('topic', '')
        season_tip = brief.get('season_tip', '')
        key_points = brief.get('key_points', [])

        prompt = f"""{VOICE_GUIDE}

Write a WhatsApp broadcast message from Dr. Kavya at {config.CLINIC_NAME}.

Topic: {topic}
Tip to share: {season_tip}
Supporting insight: {key_points[0] if key_points else ''}

WHATSAPP IS COMPLETELY DIFFERENT:
- This is a personal message, not a marketing email
- 60-80 words MAX — people read WhatsApp quickly
- Write as if Dr. Kavya is personally messaging a patient she knows
- ONE specific tip — do not give a list of things
- Use *bold* sparingly (1-2 times max) for the key phrase
- End with: either "Reply BOOK to schedule" OR "Call 96062 09376 to talk to us"
- No "Hello Friend", no "Dear Patient", no corporate language
- A natural opener like "The rains have been something else this week." or just dive into the insight

GOOD EXAMPLE:
"The rains have hit hard this week. I've been seeing a lot of joint stiffness and digestive slowdown
in my consultations — completely expected in monsoon. One thing that genuinely helps: *warm sesame
oil on your feet and calves before bed*. Five minutes, that's all. It grounds Vata and you'll
notice better sleep within a week. If you're dealing with more than that, come in.
Reply BOOK and we'll sort out a time. — Dr. Kavya"

BAD EXAMPLE:
"🙏 Hello Friend! As monsoon arrives, your body needs extra care. Sip warm water to boost your
Agni (digestive fire)! Reply BOOK or call us to transform your wellness journey! 🌿"

OUTPUT — valid JSON only:
{{
  "caption": "Full WhatsApp message (\\n for line breaks, *word* for bold)",
  "hashtags": "",
  "cta": "Reply BOOK",
  "platform": "whatsapp"
}}"""

        resp = self._client.messages.create(
            model='claude-sonnet-4-5',
            max_tokens=400,
            messages=[{'role': 'user', 'content': prompt}],
        )
        return self._parse_json(resp.content[0].text)

    # ── Image prompts ─────────────────────────────────────────────────────────

    def _write_image_prompts(self, brief: dict) -> list[str]:
        """
        Generate 3 image prompts for gpt-image-1.
        SAFETY RULES (strictly enforced by OpenAI moderation):
          - No people touching other people
          - No massage/body-contact actions shown on a person
          - Focus on: environments, objects, ingredients, solo peaceful person
        """
        topic      = brief.get('topic', 'Ayurvedic Wellness')
        key_points = brief.get('key_points', [])

        prompt = f"""Generate 3 image generation prompts for an Ayurvedic clinic's Instagram.

Topic: {topic}
Key themes: {', '.join(key_points[:2])}
Clinic: {config.CLINIC_NAME}, Kengeri, Bangalore

Each prompt must be a DIFFERENT visual category:
1. CLINIC ENVIRONMENT — warm, inviting treatment room or consultation space with NO people.
   Props: copper vessels, white cotton, wooden furniture, warm lamps, herbal jars, brass bowls.
2. INGREDIENT STILL LIFE — artistic flat-lay of Ayurvedic herbs, roots, oils, or seasonal plants.
   Style: dark wooden surface or marble, warm side lighting, shallow depth of field.
3. LIFESTYLE — ONE person, fully clothed in natural Indian clothing, in a calm activity:
   drinking herbal tea, meditating by a window, or journaling outdoors. No treatment being given.

SAFETY RULES (violating these causes the API to reject the image):
✗ NO therapist/practitioner touching or treating a person
✗ NO hands-on-body contact of any kind
✗ NO partially clothed people
✓ Safe: empty rooms, objects, solo person at rest

Style for all: "warm golden light, natural textures, Indian aesthetic, photorealistic, professional photography, 2:3 portrait ratio, no text"

OUTPUT — valid JSON only:
{{
  "prompts": [
    "Detailed prompt 1 (clinic environment, no people)...",
    "Detailed prompt 2 (ingredient still life)...",
    "Detailed prompt 3 (solo lifestyle person)..."
  ]
}}"""

        resp = self._client.messages.create(
            model='claude-haiku-4-5-20251001',
            max_tokens=600,
            messages=[{'role': 'user', 'content': prompt}],
        )
        data = self._parse_json(resp.content[0].text)
        return data.get('prompts', [
            (
                'Empty Ayurvedic treatment room, warm wooden table with folded white cotton linen, '
                'brass oil lamp glowing, copper vessels with herbs, monsoon rain visible through window, '
                'warm golden light, Indian aesthetic, photorealistic, professional photography, portrait'
            ),
            (
                'Flat-lay of Ayurvedic monsoon herbs — fresh tulsi leaves, dry ginger, black pepper, '
                'turmeric root, sesame oil in a small brass bowl, arranged on dark teak wood, '
                'warm side lighting, shallow depth of field, professional food photography, portrait'
            ),
            (
                'A woman in a cotton kurta sitting cross-legged by a rain-streaked window, '
                'holding a ceramic cup of herbal tea with both hands, peaceful expression, '
                'morning light, monsoon outside, cozy Indian home interior, photorealistic, portrait'
            ),
        ])

    # ── JSON parser ───────────────────────────────────────────────────────────

    @staticmethod
    def _parse_json(text: str) -> dict:
        text = text.strip()
        text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\s*```$', '', text.strip()).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r'\{[\s\S]*\}', text)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass
        return {'caption': text[:500], 'hashtags': '', 'cta': '', 'platform': 'unknown'}
