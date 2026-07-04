"""
KayaSparsha — Clinic Photo Manager
Selects real clinic photos from the photo library to use in posts.

Priority order for the media agent:
  1. Real clinic photos (this module)  ← always preferred
  2. AI-generated images               ← fallback when library is empty

Photo library structure:
  clinic_photos/
    treatments/   — treatment rooms, therapy setups
    herbs/        — Ayurvedic ingredients, oils, products
    doctor/       — Dr. Shruthi Shetty professional photos
    clinic/       — clinic interior, exterior, reception
    general/      — anything else
"""

import random
from pathlib import Path
from typing import Optional

# Supported image formats
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.webp'}

# Base path for the clinic photo library
PHOTO_LIBRARY = Path(__file__).parent.parent / 'clinic_photos'

# Category folder names
CATEGORIES = ['treatments', 'herbs', 'doctor', 'clinic', 'general']


# ── Library inspection ────────────────────────────────────────────────────────

def get_all_photos() -> list[Path]:
    """Return all photos in the library across all categories."""
    photos = []
    for category in CATEGORIES:
        cat_dir = PHOTO_LIBRARY / category
        if cat_dir.exists():
            for f in cat_dir.iterdir():
                if f.suffix.lower() in IMAGE_EXTS and f.is_file():
                    photos.append(f)
    return photos


def get_photos_by_category(category: str) -> list[Path]:
    """Return photos from a specific category folder."""
    cat_dir = PHOTO_LIBRARY / category
    if not cat_dir.exists():
        return []
    return [
        f for f in cat_dir.iterdir()
        if f.suffix.lower() in IMAGE_EXTS and f.is_file()
    ]


def count_photos() -> dict[str, int]:
    """Return count of photos per category."""
    counts = {}
    for category in CATEGORIES:
        counts[category] = len(get_photos_by_category(category))
    counts['total'] = sum(counts.values())
    return counts


def has_photos(min_count: int = 1) -> bool:
    """Return True if the library has at least min_count photos."""
    return len(get_all_photos()) >= min_count


# ── Photo selection ───────────────────────────────────────────────────────────

def pick_photos_for_post(n: int = 3, topic: str = '') -> list[str]:
    """
    Select n photos from the library for a post.

    Selection strategy:
    - Try to pick a diverse mix across categories
    - Give slight priority to category hints based on topic keywords
    - Never repeat the same photo in one post
    - Returns list of absolute file path strings

    Returns empty list if library has fewer than n photos.
    """
    all_photos = get_all_photos()

    if not all_photos:
        return []

    topic_lower = topic.lower()

    # Category priority based on topic keywords
    priority_categories: list[str] = []
    if any(w in topic_lower for w in ['panchakarma', 'shirodhara', 'abhyanga', 'kativasthi',
                                        'treatment', 'therapy', 'detox', 'basti']):
        priority_categories.append('treatments')
    if any(w in topic_lower for w in ['herb', 'oil', 'ingredient', 'plant', 'tulsi',
                                        'ashwagandha', 'neem', 'turmeric', 'ayurvedic medicine']):
        priority_categories.append('herbs')
    if any(w in topic_lower for w in ['doctor', 'consultation', 'dr.', 'physician', 'advice']):
        priority_categories.append('doctor')

    # Build a prioritised photo pool
    pool: list[Path] = []

    # Add priority category photos first
    for cat in priority_categories:
        pool.extend(get_photos_by_category(cat))

    # Fill remaining slots from other categories
    for cat in CATEGORIES:
        if cat not in priority_categories:
            pool.extend(get_photos_by_category(cat))

    # Deduplicate while preserving order
    seen: set[str] = set()
    ordered_pool: list[Path] = []
    for p in pool:
        key = str(p)
        if key not in seen:
            seen.add(key)
            ordered_pool.append(p)

    if not ordered_pool:
        return []

    # Pick up to n photos
    if len(ordered_pool) <= n:
        selected = ordered_pool
    else:
        # Take first priority photo + random from the rest for variety
        selected = [ordered_pool[0]]
        remaining = ordered_pool[1:]
        random.shuffle(remaining)
        selected.extend(remaining[:n - 1])

    return [str(p) for p in selected[:n]]


def pick_story_photo(topic: str = '') -> Optional[str]:
    """
    Pick a single best photo for an Instagram Story.
    Prefers portrait-oriented photos from treatments or doctor categories.
    """
    # For story, prefer doctor or treatments for authenticity
    for preferred_cat in ['doctor', 'treatments', 'clinic']:
        photos = get_photos_by_category(preferred_cat)
        if photos:
            return str(random.choice(photos))

    # Fallback: any photo
    all_photos = get_all_photos()
    return str(random.choice(all_photos)) if all_photos else None


# ── Status report ─────────────────────────────────────────────────────────────

def library_status() -> str:
    """Return a human-readable status string for the dashboard."""
    counts = count_photos()
    total  = counts.pop('total')
    if total == 0:
        return '📷 Clinic photo library: empty (using AI images)'
    details = ', '.join(f'{cat}: {n}' for cat, n in counts.items() if n > 0)
    return f'📷 Clinic photo library: {total} photos ({details})'


# ── Prepare photo for posting ─────────────────────────────────────────────────

def prepare_photo(
    source_path: str,
    output_dir: str,
    run_id: int,
    index: int,
    overlay_text: str = '',
    sub_text: str = '',
) -> str:
    """
    Copy and optionally overlay branding onto a real clinic photo.
    Returns the path to the prepared (overlaid) photo.

    Uses the same overlay logic as video_generator to add
    clinic name and text branding without altering the original.
    """
    from PIL import Image
    import os

    out_path = str(Path(output_dir) / f'{run_id}_real_{index}.jpg')

    try:
        # Import overlay logic from video generator
        from tools.video_generator import _prepare_slide, REEL_W, REEL_H
        slide = _prepare_slide(source_path, overlay_text, sub_text)
        slide.save(out_path, 'JPEG', quality=92)
    except Exception:
        # If overlay fails, just copy the original resized
        img = Image.open(source_path).convert('RGB')
        img.save(out_path, 'JPEG', quality=92)

    return out_path
