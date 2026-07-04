"""
KayaSparsha — Video Generator
Creates Instagram Reel-ready MP4 slideshows from a list of images.

Strategy:
  1. Load each image (from local path) with Pillow
  2. Resize + crop to 1080×1920 (9:16 portrait) for Reels
  3. Burn a text overlay (topic + key point) onto each slide
  4. Stitch frames into an MP4 using imageio[ffmpeg]
     → Falls back to animated GIF if imageio-ffmpeg is not available

Output:  /tmp/kaya_images/{run_id}_reel.mp4  (or .gif)
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

import config

REEL_W, REEL_H = 1088, 1920   # Nearest multiple of 16 to 1080×1920 — required by H.264 codec
SLIDE_SECONDS   = 4            # seconds each slide is shown
FPS             = 24           # output frame rate
_OUTPUT_DIR     = Path(config.IMAGE_UPLOAD_DIR)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_font(size: int) -> ImageFont.FreeTypeFont:
    """Try to load a system font, fall back to PIL default."""
    candidates = [
        '/System/Library/Fonts/Supplemental/Arial.ttf',    # macOS
        '/System/Library/Fonts/Helvetica.ttc',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',  # Ubuntu
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    """Wrap text to fit within max_width pixels."""
    words = text.split()
    lines: list[str] = []
    current = ''
    for word in words:
        test = f'{current} {word}'.strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _prepare_slide(
    img_path: str,
    overlay_text: str,
    sub_text: str = '',
) -> Image.Image:
    """
    Load, resize, and add overlay text to a single slide image.
    Returns a PIL Image in REEL_W × REEL_H format.
    """
    # Load and smart-crop to 9:16
    img = Image.open(img_path).convert('RGB')
    orig_w, orig_h = img.size
    target_ratio = REEL_W / REEL_H

    # Crop the center to target ratio
    if orig_w / orig_h > target_ratio:
        new_w = int(orig_h * target_ratio)
        offset = (orig_w - new_w) // 2
        img = img.crop((offset, 0, offset + new_w, orig_h))
    else:
        new_h = int(orig_w / target_ratio)
        offset = (orig_h - new_h) // 2
        img = img.crop((0, offset, orig_w, offset + new_h))

    img = img.resize((REEL_W, REEL_H), Image.LANCZOS)

    # Semi-transparent dark gradient at bottom for text legibility
    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw_ov = ImageDraw.Draw(overlay)
    gradient_top = REEL_H - 550
    for y in range(gradient_top, REEL_H):
        alpha = int(180 * (y - gradient_top) / (REEL_H - gradient_top))
        draw_ov.line([(0, y), (REEL_W, y)], fill=(0, 0, 0, alpha))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')

    draw = ImageDraw.Draw(img)

    # Logo watermark (top-left)
    logo_font = _load_font(36)
    draw.text((40, 50), '🌿 KayaSparsha', font=logo_font, fill=(255, 255, 255))

    # Main overlay text
    if overlay_text:
        main_font = _load_font(72)
        padding = 60
        max_w = REEL_W - padding * 2
        lines = _wrap_text(overlay_text, main_font, max_w, draw)
        y = REEL_H - 380
        for line in lines[:4]:   # max 4 lines
            bbox = draw.textbbox((0, 0), line, font=main_font)
            x = (REEL_W - (bbox[2] - bbox[0])) // 2
            # Shadow
            draw.text((x + 2, y + 2), line, font=main_font, fill=(0, 0, 0, 180))
            draw.text((x, y), line, font=main_font, fill=(255, 255, 255))
            y += bbox[3] - bbox[1] + 12

    # Sub text (smaller, below main)
    if sub_text:
        sub_font = _load_font(44)
        padding = 60
        max_w = REEL_W - padding * 2
        lines = _wrap_text(sub_text, sub_font, max_w, draw)
        y_sub = REEL_H - 160
        for line in lines[:2]:
            bbox = draw.textbbox((0, 0), line, font=sub_font)
            x = (REEL_W - (bbox[2] - bbox[0])) // 2
            draw.text((x, y_sub), line, font=sub_font, fill=(200, 240, 200))
            y_sub += bbox[3] - bbox[1] + 8

    return img


# ── MP4 via imageio ───────────────────────────────────────────────────────────

def _create_mp4_imageio(
    slides: list[Image.Image],
    output_path: str,
) -> bool:
    """
    Stitch slides into MP4 using imageio[ffmpeg].
    Each slide is held for SLIDE_SECONDS at FPS fps.
    Returns True on success.
    """
    try:
        import imageio
        import numpy as np

        frames_per_slide = SLIDE_SECONDS * FPS

        with imageio.get_writer(
            output_path,
            fps=FPS,
            codec='libx264',
            quality=8,
            pixelformat='yuv420p',
            output_params=['-movflags', '+faststart'],
        ) as writer:
            for slide in slides:
                frame = np.array(slide)
                for _ in range(frames_per_slide):
                    writer.append_data(frame)

        return True

    except ImportError:
        print('[video] imageio not installed — trying ffmpeg fallback')
        return False
    except Exception as e:
        print(f'[video] imageio MP4 failed: {e}')
        return False


# ── MP4 via ffmpeg subprocess ─────────────────────────────────────────────────

def _create_mp4_ffmpeg(
    image_paths: list[str],
    output_path: str,
) -> bool:
    """
    Use system ffmpeg to create a slideshow MP4 from image files.
    Uses xfade filter for smooth crossfade transitions.
    """
    try:
        # Write a concat file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            concat_file = f.name
            for p in image_paths:
                f.write(f"file '{p}'\nduration {SLIDE_SECONDS}\n")
            # ffmpeg requires repeating the last file with no duration
            f.write(f"file '{image_paths[-1]}'\n")

        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat', '-safe', '0', '-i', concat_file,
            '-vf', f'scale={REEL_W}:{REEL_H}:force_original_aspect_ratio=decrease,pad={REEL_W}:{REEL_H}:(ow-iw)/2:(oh-ih)/2',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart',
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        os.unlink(concat_file)

        if result.returncode == 0:
            return True
        else:
            print(f'[video] ffmpeg error: {result.stderr[-500:]}')
            return False

    except FileNotFoundError:
        print('[video] ffmpeg not found in PATH')
        return False
    except Exception as e:
        print(f'[video] ffmpeg subprocess failed: {e}')
        return False


# ── Animated GIF fallback ─────────────────────────────────────────────────────

def _create_gif(slides: list[Image.Image], output_path: str) -> bool:
    """Create an animated GIF as last-resort fallback (no external deps)."""
    try:
        small = [s.resize((540, 960), Image.LANCZOS) for s in slides]
        small[0].save(
            output_path,
            save_all=True,
            append_images=small[1:],
            duration=SLIDE_SECONDS * 1000,
            loop=0,
        )
        return True
    except Exception as e:
        print(f'[video] GIF fallback failed: {e}')
        return False


# ── Public API ────────────────────────────────────────────────────────────────

def create_reel(
    image_paths: list[str],
    texts: list[tuple[str, str]],  # [(main_text, sub_text), ...]
    run_id: int,
    output_dir: Optional[str] = None,
) -> Optional[str]:
    """
    Create an Instagram Reel MP4 from a list of images.

    Args:
        image_paths: list of local image file paths (at least 1, up to 5)
        texts:       list of (main_overlay, sub_text) for each slide
                     If shorter than image_paths, last entry is reused.
        run_id:      used to name the output file
        output_dir:  where to save; defaults to IMAGE_UPLOAD_DIR

    Returns:
        Path to the MP4 (or GIF) file, or None if all methods fail.
    """
    if not image_paths:
        print('[video] No images provided — cannot create reel')
        return None

    out_dir = Path(output_dir or config.IMAGE_UPLOAD_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Pad texts list to match image count
    while len(texts) < len(image_paths):
        texts.append(texts[-1] if texts else ('KayaSparsha', ''))

    # Prepare slides with PIL
    print(f'[video] Preparing {len(image_paths)} slides...')
    slides: list[Image.Image] = []
    temp_paths: list[str] = []
    for i, (img_path, (main_txt, sub_txt)) in enumerate(zip(image_paths, texts)):
        try:
            slide = _prepare_slide(img_path, main_txt, sub_txt)
            slides.append(slide)
            # Save temp image for ffmpeg fallback
            temp_path = str(out_dir / f'_slide_{run_id}_{i}.jpg')
            slide.save(temp_path, 'JPEG', quality=92)
            temp_paths.append(temp_path)
        except Exception as e:
            print(f'[video] Slide {i} prep failed: {e}')

    if not slides:
        print('[video] All slides failed to prepare')
        return None

    mp4_path = str(out_dir / f'{run_id}_reel.mp4')

    # Method 1: imageio[ffmpeg]
    if _create_mp4_imageio(slides, mp4_path):
        print(f'[video] MP4 created (imageio): {mp4_path}')
        _cleanup_temp(temp_paths)
        return mp4_path

    # Method 2: system ffmpeg
    if _create_mp4_ffmpeg(temp_paths, mp4_path):
        print(f'[video] MP4 created (ffmpeg): {mp4_path}')
        _cleanup_temp(temp_paths)
        return mp4_path

    # Method 3: animated GIF
    gif_path = str(out_dir / f'{run_id}_reel.gif')
    if _create_gif(slides, gif_path):
        print(f'[video] GIF created (fallback): {gif_path}')
        _cleanup_temp(temp_paths)
        return gif_path

    print('[video] All video creation methods failed')
    _cleanup_temp(temp_paths)
    return None


def _cleanup_temp(paths: list[str]):
    for p in paths:
        try:
            os.unlink(p)
        except Exception:
            pass
