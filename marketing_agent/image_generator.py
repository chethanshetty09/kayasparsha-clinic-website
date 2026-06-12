"""
KayaSparsha Marketing Agent — Image Generator
Generates post images using DALL·E 3 and saves/uploads them.
"""
import os
import uuid
import requests
from openai import OpenAI
import config

client = OpenAI(api_key=config.OPENAI_API_KEY)

# Style prefix appended to every prompt for brand consistency
STYLE_PREFIX = (
    "Photorealistic, warm golden-hour lighting, earthy Kerala Ayurvedic aesthetic. "
    "Wooden surfaces, copper vessels, fresh green herbs, terracotta. "
    "No text, no logos, no watermarks. Clean and serene. Professional clinic photography style. "
    "Colour palette: deep forest green, warm ochre, ivory, copper. "
)


def generate_image(prompt: str, size: str = '1024x1024') -> str:
    """
    Generate an image with DALL·E 3 and save it locally.
    Returns: local file path of saved image.

    size options: '1024x1024' (square/feed), '1024x1792' (portrait/story),
                  '1792x1024' (landscape)
    """
    full_prompt = STYLE_PREFIX + prompt

    os.makedirs(config.IMAGE_UPLOAD_DIR, exist_ok=True)

    response = client.images.generate(
        model='dall-e-3',
        prompt=full_prompt,
        n=1,
        size=size,
        quality='standard',    # use 'hd' for hero images
        style='natural',
    )

    image_url = response.data[0].url

    # Download and save locally
    filename = f"kaya_{uuid.uuid4().hex[:8]}.jpg"
    local_path = os.path.join(config.IMAGE_UPLOAD_DIR, filename)

    img_response = requests.get(image_url, timeout=30)
    img_response.raise_for_status()
    with open(local_path, 'wb') as f:
        f.write(img_response.content)

    print(f'[IMAGE] Saved: {local_path}')
    return local_path


def upload_image_to_hosting(local_path: str) -> str:
    """
    Upload image to your hosting bucket so Instagram can access it via public URL.
    Returns: public URL string.

    Supports: S3 (via boto3), Cloudflare R2, or simple file-copy to nginx-served folder.
    Configure IMAGE_BUCKET_URL in config.py.

    Currently: returns a placeholder — implement for your chosen hosting.
    """
    if not config.IMAGE_BUCKET_URL:
        # Fallback: assume the file is served from the clinic server directly
        filename = os.path.basename(local_path)
        return f'https://kayasparshaclinic.com/media/social/{filename}'

    # ── S3 / R2 upload example ────────────────────────────────────────────────
    # import boto3
    # s3 = boto3.client('s3',
    #     aws_access_key_id=os.environ['AWS_KEY'],
    #     aws_secret_access_key=os.environ['AWS_SECRET'],
    #     region_name='ap-south-1'
    # )
    # bucket = os.environ.get('S3_BUCKET', 'kayasparsha-assets')
    # key = f'social/{os.path.basename(local_path)}'
    # s3.upload_file(local_path, bucket, key, ExtraArgs={'ACL': 'public-read'})
    # return f'{config.IMAGE_BUCKET_URL}/{key}'

    filename = os.path.basename(local_path)
    return f'{config.IMAGE_BUCKET_URL}/social/{filename}'


def get_image_url(prompt: str, size: str = '1024x1024') -> str:
    """One-shot: generate image and return its public URL."""
    local = generate_image(prompt, size=size)
    return upload_image_to_hosting(local)
