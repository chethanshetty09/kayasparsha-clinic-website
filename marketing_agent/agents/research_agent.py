"""
KayaSparsha — Research Agent
Discovers trending Ayurvedic topics from multiple web sources,
then uses Claude to synthesise a structured research brief.

Data sources:
  1. DuckDuckGo (free, no API key)
  2. PubMed (NIH, free)
  3. Reddit r/Ayurveda (RSS, free)
  4. Curated seasonal topic library (offline fallback)
"""
import json
import re
import time
from datetime import datetime

import anthropic

import config
import pipeline_db as db
from agents.base_agent import BaseAgent, AgentStatus
from tools.web_search import search_ddg, search_pubmed, get_reddit_posts


# Seasonal + evergreen Ayurveda search queries
_SEASON_QUERIES: dict[tuple, list[str]] = {
    (6, 7, 8, 9): [                               # Monsoon
        'panchakarma monsoon season benefits India 2026',
        'ayurveda monsoon health tips Bangalore',
        'virechana basti monsoon detox trending',
    ],
    (12, 1, 2): [                                  # Winter
        'ayurveda winter immunity boost India',
        'abhyanga winter care vata dosha',
        'kativasthi back pain winter ayurveda',
    ],
    (3, 4, 5): [                                   # Summer
        'shirodhara summer stress relief bangalore',
        'pitta dosha summer cooling ayurveda',
        'ayurvedic skin care summer heat India',
    ],
    (10, 11): [                                    # Autumn
        'panchakarma autumn detox ayurveda',
        'vata dosha balance autumn tips',
        'ayurveda stress relief urban professionals India',
    ],
}

_EVERGREEN_QUERIES = [
    'panchakarma treatment benefits trending 2026',
    'ayurvedic wellness clinic Instagram trends India',
    'shirodhara stress anxiety ayurveda popular',
]


class ResearchAgent(BaseAgent):

    def __init__(self):
        super().__init__('Research Agent')
        self._client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(self, run_id: int, topic_hint: str = '') -> dict:
        """
        Run the full research pipeline.
        Returns the structured research brief dict (also saved to pipeline_db).
        """
        self._running('Picking search queries...')
        db.log_agent(run_id, 'research', 'Research phase started')

        try:
            queries = self._seasonal_queries(topic_hint)
            raw_results: list[dict] = []

            # ── DuckDuckGo ────────────────────────────────────────────────────
            for q in queries[:3]:
                self._running(f'DDG: {q[:50]}')
                hits = search_ddg(q, max_results=6)
                raw_results.extend(hits)
                db.log_agent(run_id, 'research', f'DDG "{q[:40]}" → {len(hits)} results')
                time.sleep(1.2)   # be polite

            # ── PubMed ────────────────────────────────────────────────────────
            self._running('PubMed: searching research papers...')
            pubmed_text = search_pubmed(topic_hint or 'panchakarma', max_results=4)
            if pubmed_text:
                raw_results.append({
                    'title': 'Recent PubMed Research',
                    'body':  pubmed_text[:1200],
                    'href':  'https://pubmed.ncbi.nlm.nih.gov',
                })
                db.log_agent(run_id, 'research', 'PubMed: research abstracts retrieved')

            # ── Reddit ────────────────────────────────────────────────────────
            self._running('Reddit: scanning Ayurveda community...')
            reddit_posts = get_reddit_posts(limit=8)
            for p in reddit_posts[:4]:
                if p.get('title'):
                    raw_results.append({
                        'title': p['title'],
                        'body':  p.get('selftext', '')[:400],
                        'href':  p.get('url', ''),
                    })
            if reddit_posts:
                db.log_agent(run_id, 'research', f'Reddit: {len(reddit_posts)} posts found')

            # ── Offline fallback ──────────────────────────────────────────────
            if len(raw_results) < 3:
                db.log_agent(run_id, 'research', 'Web search sparse — using curated topics', 'warn')
                raw_results.extend(self._curated_context())

            # ── Synthesise ────────────────────────────────────────────────────
            self._running('Claude: synthesising research brief...')
            db.log_agent(run_id, 'research', f'Sending {len(raw_results)} sources to Claude for synthesis')
            brief = self._synthesise(raw_results, topic_hint)

            # ── Persist ───────────────────────────────────────────────────────
            brief_id = db.save_research(run_id, brief)
            summary  = brief.get('summary', '')[:120]
            db.log_agent(run_id, 'research', f'Brief saved (topic: {brief["topic"]})')
            self._done(summary)

            return {'brief_id': brief_id, **brief}

        except Exception as exc:
            db.log_agent(run_id, 'research', f'Research failed: {exc}', 'error')
            self._fail(exc)
            raise

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _seasonal_queries(self, hint: str) -> list[str]:
        month = datetime.now().month
        for months, queries in _SEASON_QUERIES.items():
            if month in months:
                seasonal = queries
                break
        else:
            seasonal = _EVERGREEN_QUERIES

        if hint:
            return [f'ayurveda {hint} benefits trending India', hint] + seasonal
        return seasonal + _EVERGREEN_QUERIES[:1]

    def _synthesise(self, results: list[dict], hint: str) -> dict:
        """Send raw search results to Claude and get a structured brief back."""
        context_lines = []
        for r in results[:18]:
            title = r.get('title', '')
            body  = r.get('body', r.get('snippet', ''))[:500]
            href  = r.get('href', r.get('url', ''))
            context_lines.append(f'SOURCE: {title}\nURL: {href}\nCONTENT: {body}\n---')

        context  = '\n'.join(context_lines)
        month_yr = datetime.now().strftime('%B %Y')

        prompt = f"""You are the head content strategist for KayaSparsha Ayurvedic Wellness Clinic, Kengeri, Bangalore.
Clinic: {config.CLINIC_NAME} | Doctor: {config.DOCTOR_NAME} ({config.DOCTOR_QUAL}) | IG: {config.CLINIC_IG_HANDLE}

Today is {month_yr}. Study the research data below and choose the SINGLE most compelling Ayurvedic topic to
feature in this week's social media campaign. Pick something seasonal, culturally relevant to Bangalore audiences,
and that can showcase the clinic's specific treatments.

RESEARCH DATA:
{context}

{'PREFERRED TOPIC HINT: ' + hint if hint else ''}

Respond with ONLY a valid JSON object — no markdown, no preamble:
{{
  "topic": "Short evocative topic (e.g. 'Monsoon Detox: Reclaim Your Energy with Panchakarma')",
  "summary": "2-3 sentences explaining why this topic resonates RIGHT NOW for Bangalore audiences",
  "key_points": [
    "Specific benefit or fact — use in carousel slide 1",
    "Specific benefit or fact — use in carousel slide 2",
    "Specific benefit or fact — use in carousel slide 3",
    "Call-to-awareness hook — use in carousel slide 4"
  ],
  "sources": [
    {{"title": "Source name", "url": "https://example.com"}}
  ],
  "trending_tags": [
    "#Ayurveda", "#Panchakarma", "#AyurvedaBangalore",
    "#KayaSparsha", "#WellnessIndia", "#AyurvedaHeals"
  ],
  "season_tip": "One powerful tip patients can act on immediately (include in caption)",
  "target_audience": "Primary audience segment for this content",
  "content_angle": "Emotional hook to open the caption with (e.g. 'Feeling drained this monsoon?')"
}}"""

        resp = self._client.messages.create(
            model='claude-opus-4-5',
            max_tokens=1800,
            messages=[{'role': 'user', 'content': prompt}],
        )
        raw = resp.content[0].text.strip()
        # Strip markdown fences if model added them
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.IGNORECASE)
        raw = re.sub(r'\s*```$', '', raw.strip()).strip()
        return json.loads(raw)

    def _curated_context(self) -> list[dict]:
        """Offline fallback content when all web searches fail."""
        month = datetime.now().month
        if month in (6, 7, 8, 9):
            return [{
                'title': 'Monsoon Panchakarma — Peak Season for Ayurveda',
                'body': (
                    'Monsoon (Varsha Ritu) is considered the BEST season for Panchakarma in Ayurveda. '
                    'The body\'s pores open due to humidity, making it highly receptive to detox therapies. '
                    'Popular monsoon treatments: Virechana (purgation), Basti (enema therapy), Shirodhara (stress). '
                    'Common monsoon complaints: joint pain, digestive issues, fungal infections, low immunity. '
                    'Bangalore urban population — high stress, sedentary jobs — benefits most from monsoon detox.'
                ),
                'href': 'https://kayasparshaclinic.com',
            }]
        elif month in (3, 4, 5):
            return [{
                'title': 'Summer Ayurveda — Pitta Cooling Treatments',
                'body': (
                    'Summer intensifies Pitta dosha causing heat, irritability, skin issues. '
                    'Cooling treatments: Shirodhara with coconut oil, Takradhara (buttermilk), Pizhichil. '
                    'Trending among IT professionals in Bangalore for burnout recovery. '
                    'Skin brightening through natural Ayurvedic facials gaining popularity.'
                ),
                'href': 'https://kayasparshaclinic.com',
            }]
        else:
            return [{
                'title': 'Ayurveda Wellness Trends — Stress & Modern Life',
                'body': (
                    'Post-pandemic surge in Ayurveda demand across India. '
                    'Panchakarma bookings up 60% in metros. '
                    'Shirodhara most searched treatment for stress and insomnia. '
                    'Bangalore IT professionals leading the wellness revival. '
                    'Preventive health packages outperforming curative treatments in popularity.'
                ),
                'href': 'https://kayasparshaclinic.com',
            }]
