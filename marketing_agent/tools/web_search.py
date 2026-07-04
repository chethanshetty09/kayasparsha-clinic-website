"""
KayaSparsha — Web Search Tools
Free search tools for ResearchAgent.  No paid API required.

Sources:
  - DuckDuckGo Instant Answer (via duckduckgo-search library, no key needed)
  - PubMed E-utilities (NIH public API, no key needed)
  - Reddit r/Ayurveda RSS feed (no key needed)
  - Serper.dev (optional, set SERPER_API_KEY in .env for better quality)
"""
import time
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

import requests

import config

_TIMEOUT = 12
_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
    )
}


# ── DuckDuckGo ────────────────────────────────────────────────────────────────

def _get_ddgs_class():
    """
    Import DDGS — handles both old package name (duckduckgo-search)
    and new name (ddgs, renamed in 2025).
    Raises ImportError if neither is installed.
    """
    try:
        from ddgs import DDGS          # new package name (pip install ddgs)
        return DDGS
    except ImportError:
        pass
    try:
        from duckduckgo_search import DDGS   # old package name
        return DDGS
    except ImportError:
        raise ImportError(
            'Neither "ddgs" nor "duckduckgo_search" is installed. '
            'Run: pip install ddgs'
        )


def search_ddg(query: str, max_results: int = 8) -> list[dict]:
    """
    Search DuckDuckGo — no API key required.
    Returns list of { title, body, href }.
    Falls back gracefully on any error.
    """
    try:
        DDGS = _get_ddgs_class()
        with DDGS() as ddgs:
            results = list(ddgs.text(
                query,
                region='in-en',
                safesearch='off',
                max_results=max_results,
            ))
        return [
            {'title': r.get('title', ''), 'body': r.get('body', ''), 'href': r.get('href', '')}
            for r in results
        ]
    except ImportError:
        print('[DDG] ddgs package not installed — falling back to Serper')
        return _search_serper(query, max_results)
    except Exception as e:
        print(f'[DDG] Search failed for "{query}": {e}')
        return _search_serper(query, max_results)


def _search_serper(query: str, max_results: int = 8) -> list[dict]:
    """
    Optional Serper.dev fallback (set SERPER_API_KEY in .env for quality results).
    $5 for 2500 searches — very cheap.
    """
    api_key = getattr(config, 'SERPER_API_KEY', '')
    if not api_key:
        return []
    try:
        res = requests.post(
            'https://google.serper.dev/search',
            json={'q': query, 'gl': 'in', 'hl': 'en', 'num': max_results},
            headers={'X-API-KEY': api_key, 'Content-Type': 'application/json'},
            timeout=_TIMEOUT,
        )
        data = res.json()
        return [
            {
                'title': r.get('title', ''),
                'body':  r.get('snippet', ''),
                'href':  r.get('link', ''),
            }
            for r in data.get('organic', [])[:max_results]
        ]
    except Exception as e:
        print(f'[Serper] Search failed: {e}')
        return []


# ── PubMed ────────────────────────────────────────────────────────────────────

def search_pubmed(query: str, max_results: int = 5) -> str:
    """
    Search PubMed (NIH) for recent Ayurvedic research papers.
    Returns a text string of concatenated abstracts (ready to feed to Claude).
    """
    try:
        # Step 1: Get IDs for matching papers
        search_url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi'
        params = {
            'db':      'pubmed',
            'term':    f'({query})[Title/Abstract] AND ayurveda[Title/Abstract]',
            'retmax':  max_results,
            'sort':    'date',
            'retmode': 'json',
        }
        res = requests.get(search_url, params=params, timeout=_TIMEOUT, headers=_HEADERS)
        ids = res.json().get('esearchresult', {}).get('idlist', [])

        if not ids:
            return ''

        # Step 2: Fetch abstracts
        fetch_url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'
        fetch_params = {
            'db':      'pubmed',
            'id':      ','.join(ids),
            'rettype': 'abstract',
            'retmode': 'text',
        }
        abstract_res = requests.get(fetch_url, params=fetch_params, timeout=_TIMEOUT, headers=_HEADERS)
        # Return first 3000 chars — enough context without overwhelming Claude
        return abstract_res.text[:3000].strip()

    except Exception as e:
        print(f'[PubMed] Search failed: {e}')
        return ''


# ── Reddit RSS ────────────────────────────────────────────────────────────────

def get_reddit_posts(subreddit: str = 'Ayurveda', limit: int = 10) -> list[dict]:
    """
    Fetch recent posts from r/Ayurveda via RSS (no API key needed).
    Returns list of { title, selftext, url }.
    """
    try:
        rss_url = f'https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}'
        res = requests.get(rss_url, headers=_HEADERS, timeout=_TIMEOUT)
        data = res.json()

        posts = []
        for child in data.get('data', {}).get('children', []):
            post = child.get('data', {})
            title = post.get('title', '')
            selftext = post.get('selftext', '')[:600]
            url = f"https://reddit.com{post.get('permalink', '')}"
            score = post.get('score', 0)

            # Only include posts with some engagement and relevant content
            if score > 5 and title:
                posts.append({'title': title, 'selftext': selftext, 'url': url, 'score': score})

        return sorted(posts, key=lambda x: x['score'], reverse=True)[:limit]

    except Exception as e:
        print(f'[Reddit] Fetch failed: {e}')
        return []


# ── Google Trends (scrape-free, keyword-based) ────────────────────────────────

AYURVEDA_TREND_KEYWORDS = [
    # Treatments
    'Panchakarma', 'Shirodhara', 'Abhyanga', 'Kativasthi', 'Nasyam',
    'Pizhichil', 'Udwarthanam', 'Njavarakizhi',
    # Conditions
    'stress relief ayurveda', 'back pain ayurveda', 'skin care ayurveda',
    'weight loss ayurveda', 'immunity boost ayurveda', 'sleep disorder ayurveda',
    # Seasonal (India)
    'monsoon ayurveda', 'detox ayurveda', 'winter immunity ayurveda',
    # Trending
    'dosha quiz', 'ayurvedic diet', 'panchakarma bangalore', 'ayurveda wellness',
]


def get_trending_ayurveda_topics(n: int = 5) -> list[str]:
    """
    Return a curated list of current trending Ayurvedic topics.
    Combines DuckDuckGo search signals with a curated keyword bank.
    """
    from datetime import datetime

    month = datetime.now().month
    # Seasonal priority topics
    if month in (6, 7, 8, 9):       # Monsoon
        priority = ['Panchakarma monsoon', 'detox ayurveda', 'immunity boost ayurveda monsoon']
    elif month in (12, 1, 2):        # Winter
        priority = ['immunity boost ayurveda winter', 'Abhyanga winter care', 'ayurvedic diet winter']
    elif month in (3, 4, 5):         # Summer
        priority = ['Shirodhara summer stress', 'pitta dosha cooling', 'skin care ayurveda summer']
    else:                            # Autumn
        priority = ['Panchakarma detox autumn', 'vata dosha balance', 'stress relief ayurveda']

    # Search DDG for fresh trend signals
    try:
        results = search_ddg('trending ayurveda treatments India 2026', max_results=5)
        ddg_topics = [r['title'] for r in results if r.get('title')][:3]
    except Exception:
        ddg_topics = []

    combined = priority + ddg_topics + AYURVEDA_TREND_KEYWORDS
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for t in combined:
        if t.lower() not in seen:
            seen.add(t.lower())
            unique.append(t)

    return unique[:n]
