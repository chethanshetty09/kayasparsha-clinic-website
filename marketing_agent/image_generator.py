"""
KayaSparsha Marketing Agent — Image Generator
Generates post images using gpt-image-1 and uploads to public hosting.

Image hosting priority:
  1. Cloudinary  — if CLOUDINARY_URL env var is set (recommended for production)
  2. imgbb       — if IMGBB_API_KEY env var is set (free, reliable)
  3. tmpfiles.org — fallback, no account needed, 1-hour expiry (fine for testing)
"""
import os
import uuid
import base64
import requests
import config

try:
    from openai import OpenAI
    _openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
except Exception:
    _openai_client = None

# Style prefix appended to every prompt for brand consistency
STYLE_PREFIX = (
    "Photorealistic, warm golden-hour lighting, earthy Kerala Ayurvedic aesthetic. "
    "Wooden surfaces, copper vessels, fresh green herbs, terracotta. "
    "No text, no logos, no watermarks. Clean and serene. Professional clinic photography style. "
    "Colour palette: deep forest green, warm ochre, ivory, copper. "
)

# gpt-image-1 supported sizes
_SIZE_MAP = {
    '1024x1792': '1024x1536',   # portrait story
    '1792x1024': '1536x1024',   # landscape
}


def _normalise_size(size: str) -> str:
    return _SIZE_MAP.get(size, size)


# ── Image generation ──────────────────────────────────────────────────────────

def generate_image(prompt: str, size: str = '1024x1024') -> str:
    """
    Generate an image with gpt-image-1 and save locally.
    Returns: local file path of the saved image.
    Raises: RuntimeError if OpenAI client is unavailable.
    """
    if not _openai_client:
        raise RuntimeError('OpenAI client not initialised — check OPENAI_API_KEY')

    full_prompt = STYLE_PREFIX + prompt
    size = _normalise_size(size)

    os.makedirs(config.IMAGE_UPLOAD_DIR, exist_ok=True)

    response = _openai_client.images.generate(
        model='gpt-image-1',
        prompt=full_prompt,
        n=1,
        size=size,
        quality='medium',   # options: 'low', 'medium', 'high', 'auto'
    )

    # gpt-image-1 always returns base64 (b64_json)
    image_b64 = response.data[0].b64_json
    image_bytes = base64.b64decode(image_b64)

    filename = f"kaya_{uuid.uuid4().hex[:8]}.jpg"
    local_path = os.path.join(config.IMAGE_UPLOAD_DIR, filename)
    with open(local_path, 'wb') as f:
        f.write(image_bytes)

    print(f'[IMAGE] Saved locally: {local_path}')
    return local_path


# ── Image hosting ─────────────────────────────────────────────────────────────

def _upload_cloudinary(local_path: str) -> str:
    """Upload to Cloudinary. Requires CLOUDINARY_URL env var."""
    import cloudinary
    import cloudinary.uploader
    cloudinary.config(cloudinary_url=config.CLOUDINARY_URL)
    result = cloudinary.uploader.upload(
        local_path,
        folder='kayasparsha',
        resource_type='image',
    )
    return result['secure_url']


def _upload_imgbb(local_path: str) -> str:
    """Upload to imgbb (free, permanent). Requires IMGBB_API_KEY env var."""
    with open(local_path, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('utf-8')
    res = requests.post(
        'https://api.imgbb.com/1/upload',
        data={'key': config.IMGBB_API_KEY, 'image': b64},
        timeout=30,
    )
    res.raise_for_status()
    data = res.json()
    if not data.get('success'):
        raise RuntimeError(f'imgbb upload failed: {data}')
    return data['data']['url']


def _upload_tmpfiles(local_path: str) -> str:
    """
    Upload to tmpfiles.org — free, no account, 1-hour expiry.
    Sufficient for Instagram (fetches the image within seconds of API call).
    """
    with open(local_path, 'rb') as f:
        res = requests.post(
            'https://tmpfiles.org/api/v1/upload',
            files={'file': f},
            timeout=30,
        )
    res.raise_for_status()
    data = res.json()
    if data.get('status') != 'success':
        raise RuntimeError(f'tmpfiles upload failed: {data}')
    # Convert viewer URL → direct download URL
    url = data['data']['url'].replace('tmpfiles.org/', 'tmpfiles.org/dl/')
    return url


def upload_image_to_hosting(local_path: str) -> str:
    """
    Upload generated image to a public host so Instagram can fetch it.
    Tries Cloudinary → imgbb → tmpfiles in order.
    """
    # 1. Cloudinary (best for production)
    if getattr(config, 'CLOUDINARY_URL', ''):
        try:
            url = _upload_cloudinary(local_path)
            print(f'[IMAGE] Uploaded to Cloudinary: {url}')
            return url
        except Exception as e:
            print(f'[IMAGE] Cloudinary upload failed, trying imgbb: {e}')

    # 2. imgbb (reliable free option)
    if getattr(config, 'IMGBB_API_KEY', ''):
        try:
            url = _upload_imgbb(local_path)
            print(f'[IMAGE] Uploaded to imgbb: {url}')
            return url
        except Exception as e:
            print(f'[IMAGE] imgbb upload failed, trying tmpfiles: {e}')

    # 3. tmpfiles.org (free fallback, 1h expiry — good enough for Instagram)
    try:
        url = _upload_tmpfiles(local_path)
        print(f'[IMAGE] Uploaded to tmpfiles.org (1h): {url}')
        return url
    except Exception as e:
        raise RuntimeError(
            f'All image hosting options failed. Last error: {e}\n'
            'Set CLOUDINARY_URL or IMGBB_API_KEY in .env for reliable hosting.'
        )


def get_image_url(prompt: str, size: str = '1024x1024') -> str:
    """One-shot: generate image and return its public URL."""
    local = generate_image(prompt, size=size)
    return upload_image_to_hosting(local)
