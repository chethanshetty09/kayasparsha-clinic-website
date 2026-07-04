"""
KayaSparsha — Media Agent
Prepares images and Reel for each pipeline run.

Photo priority order:
  1. Real clinic photos  (clinic_photos/ library)  ← always preferred
  2. AI-generated images (gpt-image-1)              ← fallback when library is empty

The Reel MP4 is always created from whatever images are selected.
"""
import base64
import os
import time
from pathlib import Path

from openai import OpenAI

import config
import pipeline_db as db
from agents.base_agent import BaseAgent
from tools.video_generator import create_reel
from tools.photo_manager   import (
    pick_photos_for_post,
    prepare_photo,
    has_photos,
    library_status,
    count_photos,
)

_client: OpenAI | None = None


def _openai() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=config.OPENAI_API_KEY)
    return _client


def _normalise_size(size: str) -> str:
    mapping = {
        '1024x1792': '1024x1536',
        '1792x1024': '1536x1024',
        '512x512':   '1024x1024',
        '256x256':   '1024x1024',
    }
    return mapping.get(size, size)


VALID_SIZES = {'1024x1024', '1024x1536', '1536x1024', 'auto'}


class MediaAgent(BaseAgent):

    def __init__(self):
        super().__init__('Media Agent')

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(
        self,
        run_id:        int,
        image_prompts: list[str],
        ig_caption:    str       = '',
        key_points:    list[str] = None,
        topic:         str       = '',
    ) -> dict:
        """
        Prepare images + Reel for a pipeline run.
        Uses real clinic photos when available; AI images as fallback.
        """
        self._running('Checking clinic photo library...')
        db.log_agent(run_id, 'media', library_status())

        out_dir = Path(config.IMAGE_UPLOAD_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)

        image_paths: list[str] = []
        image_urls:  list[str] = []
        media_ids:   list[int] = []
        used_real_photos = False

        # ── Decision: real photos vs AI ───────────────────────────────────────
        photo_counts = count_photos()
        total_real   = photo_counts.get('total', 0)

        if total_real >= 1:
            # ── Use real clinic photos ────────────────────────────────────────
            used_real_photos = True
            n_needed = min(3, total_real)
            db.log_agent(run_id, 'media',
                         f'Using real clinic photos ({total_real} available, selecting {n_needed})')

            self._running(f'Selecting {n_needed} real clinic photos...')
            raw_paths = pick_photos_for_post(n=n_needed, topic=topic or ig_caption[:80])

            kp = (key_points or [])[:3]
            while len(kp) < len(raw_paths):
                kp.append(config.CLINIC_IG_HANDLE)

            for i, raw_path in enumerate(raw_paths):
                self._running(f'Preparing real photo {i+1}/{n_needed}...')
                try:
                    prepared = prepare_photo(
                        source_path  = raw_path,
                        output_dir   = str(out_dir),
                        run_id       = run_id,
                        index        = i,
                        overlay_text = kp[i] if i < len(kp) else '',
                        sub_text     = config.CLINIC_IG_HANDLE,
                    )
                    image_paths.append(prepared)
                    db.log_agent(run_id, 'media',
                                 f'Real photo {i+1} prepared: {Path(raw_path).name}')
                except Exception as e:
                    db.log_agent(run_id, 'media',
                                 f'Real photo {i+1} prep failed: {e}', 'error')

        else:
            # ── Fallback: AI-generated images ─────────────────────────────────
            db.log_agent(run_id, 'media',
                         'No real photos found — generating with AI (add photos to clinic_photos/ to skip this)')
            db.log_agent(run_id, 'media',
                         f'Generating {min(3, len(image_prompts))} images with gpt-image-1...')

            for i, prompt in enumerate(image_prompts[:3]):
                self._running(f'AI image {i+1}/{min(len(image_prompts), 3)}...')
                db.log_agent(run_id, 'media', f'Prompt: {prompt[:70]}...')
                try:
                    local_path = self._generate_image(
                        prompt  = prompt,
                        run_id  = run_id,
                        index   = i,
                        out_dir = str(out_dir),
                    )
                    image_paths.append(local_path)
                    db.log_agent(run_id, 'media', f'AI image {i+1} generated')
                except Exception as e:
                    db.log_agent(run_id, 'media', f'AI image {i+1} failed: {e}', 'error')
                time.sleep(2)

        if not image_paths:
            msg = 'No images available — add photos to clinic_photos/ or check OPENAI_API_KEY'
            db.log_agent(run_id, 'media', msg, 'error')
            self._fail(RuntimeError(msg))
            raise RuntimeError(msg)

        # ── Upload to public hosting ──────────────────────────────────────────
        self._running('Uploading images...')
        content_items = db.get_content(run_id)
        cid = content_items[0]['id'] if content_items else 0

        for i, local_path in enumerate(image_paths):
            try:
                url = self._upload(local_path)
                image_urls.append(url)
                mid = db.save_media(run_id, cid, 'image', local_path, url)
                media_ids.append(mid)
                src = 'real photo' if used_real_photos else 'AI image'
                db.log_agent(run_id, 'media', f'{src} {i+1} uploaded: {url[:60]}')
            except Exception as e:
                db.log_agent(run_id, 'media', f'Upload {i+1} failed: {e}', 'error')

        # ── Create Reel ───────────────────────────────────────────────────────
        video_path: str | None = None
        if getattr(config, 'VIDEO_GENERATION_ENABLED', True) and image_paths:
            self._running('Creating Reel MP4...')
            db.log_agent(run_id, 'media', 'Creating Reel slideshow from images...')
            try:
                kp = (key_points or [])[:3]
                while len(kp) < len(image_paths):
                    kp.append(ig_caption[:50] if ig_caption else 'KayaSparsha')

                slide_texts = [
                    (kp[i] if i < len(kp) else 'KayaSparsha Wellness', config.CLINIC_IG_HANDLE)
                    for i in range(len(image_paths))
                ]
                video_path = create_reel(
                    image_paths = image_paths,
                    texts       = slide_texts,
                    run_id      = run_id,
                )
                if video_path:
                    db.save_media(run_id, cid, 'video', video_path, '')
                    db.log_agent(run_id, 'media', f'Reel created: {Path(video_path).name}')
                else:
                    db.log_agent(run_id, 'media', 'Reel creation returned no output', 'warn')
            except Exception as e:
                db.log_agent(run_id, 'media', f'Reel creation failed (non-critical): {e}', 'warn')

        source_label = 'real photos' if used_real_photos else 'AI images'
        summary = f'{len(image_urls)} {source_label}, reel: {"yes" if video_path else "no"}'
        self._done(summary)
        db.log_agent(run_id, 'media', f'Media phase complete — {summary}')

        return {
            'image_paths':      image_paths,
            'image_urls':       image_urls,
            'video_path':       video_path,
            'media_ids':        media_ids,
            'used_real_photos': used_real_photos,
        }

    # ── AI image generation ───────────────────────────────────────────────────

    def _generate_image(self, prompt: str, run_id: int, index: int, out_dir: str) -> str:
        size = _normalise_size('1024x1536')
        if size not in VALID_SIZES:
            size = '1024x1536'

        response = _openai().images.generate(
            model   = 'gpt-image-1',
            prompt  = prompt,
            size    = size,
            quality = 'medium',
            n       = 1,
        )

        b64_data = response.data[0].b64_json
        if not b64_data:
            raise ValueError('gpt-image-1 returned no b64_json data')

        img_bytes = base64.b64decode(b64_data)
        filepath  = os.path.join(out_dir, f'{run_id}_img_{index}.jpg')
        with open(filepath, 'wb') as f:
            f.write(img_bytes)
        return filepath

    # ── Image hosting ─────────────────────────────────────────────────────────

    def _upload(self, local_path: str) -> str:
        import requests

        if getattr(config, 'CLOUDINARY_URL', ''):
            try:
                return self._upload_cloudinary(local_path)
            except Exception as e:
                print(f'[MEDIA] Cloudinary failed: {e}')

        if getattr(config, 'IMGBB_API_KEY', ''):
            try:
                return self._upload_imgbb(local_path, requests)
            except Exception as e:
                print(f'[MEDIA] imgbb failed: {e}')

        return self._upload_tmpfiles(local_path, requests)

    def _upload_cloudinary(self, local_path: str) -> str:
        import cloudinary, cloudinary.uploader
        cloudinary.config(cloudinary_url=config.CLOUDINARY_URL)
        res = cloudinary.uploader.upload(local_path, folder='kayasparsha', resource_type='image')
        return res['secure_url']

    def _upload_imgbb(self, local_path: str, requests) -> str:
        with open(local_path, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode()
        res = requests.post(
            'https://api.imgbb.com/1/upload',
            data={'key': config.IMGBB_API_KEY, 'image': img_b64},
            timeout=30,
        )
        return res.json()['data']['url']

    def _upload_tmpfiles(self, local_path: str, requests) -> str:
        with open(local_path, 'rb') as f:
            res = requests.post('https://tmpfiles.org/api/v1/upload',
                                files={'file': f}, timeout=30)
        url = res.json()['data']['url']
        return url.replace('tmpfiles.org/', 'tmpfiles.org/dl/')
