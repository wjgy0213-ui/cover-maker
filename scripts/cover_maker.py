#!/usr/bin/env python3
"""Cover Maker — Generate social media covers with AI backgrounds + photo compositing + 3D text."""

import argparse
import base64
import json
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("ERROR: Pillow required. Install: pip install Pillow", file=sys.stderr)
    sys.exit(1)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
FONT_SEARCH_PATHS = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",  # macOS — W6 bold at index 2
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",  # Linux
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]

FONT_INDEX_BOLD = {
    "Hiragino Sans GB.ttc": 2,  # W6
    "PingFang.ttc": 0,
    "STHeiti Medium.ttc": 1,
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_font():
    """Find the best available CJK font and its bold index."""
    for fp in FONT_SEARCH_PATHS:
        if os.path.exists(fp):
            basename = os.path.basename(fp)
            idx = FONT_INDEX_BOLD.get(basename, 0)
            return fp, idx
    return None, 0


def parse_color(s: str) -> tuple:
    """Parse 'R,G,B' string into tuple."""
    parts = [int(x.strip()) for x in s.split(",")]
    if len(parts) == 3:
        return tuple(parts)
    raise ValueError(f"Invalid color: {s}")


def generate_background_gemini(prompt: str, api_key: str, model: str = "gemini-2.5-flash-image") -> Image.Image:
    """Generate a background image using Gemini Image Generation API."""
    try:
        import requests
    except ImportError:
        print("ERROR: requests required for AI generation. Install: pip install requests", file=sys.stderr)
        sys.exit(1)

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    full_prompt = (
        f"Generate a high-quality BACKGROUND image (NO person/human in it). "
        f"Leave a clear empty space in the center-bottom for a person to be composited later. "
        f"Vertical/portrait composition (3:4 ratio). "
        f"Scene: {prompt}"
    )

    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
    }

    print(f"🎨 Generating background with {model}...", file=sys.stderr)
    resp = requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=120)

    if resp.status_code != 200:
        print(f"ERROR: Gemini API returned {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
        sys.exit(1)

    data = resp.json()
    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            if "inlineData" in part:
                img_bytes = base64.b64decode(part["inlineData"]["data"])
                from io import BytesIO
                img = Image.open(BytesIO(img_bytes)).convert("RGBA")
                print(f"✅ Background generated ({img.size[0]}×{img.size[1]})", file=sys.stderr)
                return img

    print("ERROR: No image in Gemini response", file=sys.stderr)
    sys.exit(1)


def fit_and_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Scale image to cover target dimensions, then center-crop."""
    w, h = img.size
    scale = max(target_w / w, target_h / h)
    new_w, new_h = int(w * scale), int(h * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def add_outline(cutout: Image.Image, outline_width: int = 8) -> Image.Image:
    """Add white outline/stroke around a transparent-background cutout."""
    cw, ch = cutout.size
    expanded = Image.new("RGBA", (cw + outline_width * 2, ch + outline_width * 2), (0, 0, 0, 0))

    alpha = cutout.split()[3]
    white = Image.new("RGBA", cutout.size, (255, 255, 255, 255))
    white.putalpha(alpha)

    step = max(1, outline_width // 4)
    for dx in range(-outline_width, outline_width + 1, step):
        for dy in range(-outline_width, outline_width + 1, step):
            if dx * dx + dy * dy <= outline_width * outline_width:
                expanded.paste(white, (outline_width + dx, outline_width + dy), white)

    expanded.paste(cutout, (outline_width, outline_width), cutout)
    return expanded


def draw_3d_text(draw, pos, text, font, face_color, shadow_color, depth=8):
    """Draw text with 3D extrusion effect."""
    x, y = pos
    # Shadow/depth layers
    for d in range(depth, 0, -1):
        ratio = d / depth
        r = int(shadow_color[0] * ratio)
        g = int(shadow_color[1] * ratio)
        b = int(shadow_color[2] * ratio)
        draw.text((x + d, y + d), text, font=font, fill=(r, g, b, 255))

    # Dark outline
    outline_w = 3
    for dx in range(-outline_w, outline_w + 1):
        for dy in range(-outline_w, outline_w + 1):
            if abs(dx) + abs(dy) > 0:
                draw.text((x + dx, y + dy), text, font=font, fill=(20, 10, 10, 255))

    # Face
    draw.text((x, y), text, font=font, fill=(*face_color, 255))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Cover Maker — AI background + compositing + 3D text")
    parser.add_argument("--cutout", help="Path to person cutout PNG (transparent bg)")
    parser.add_argument("--background", help="Path to existing background image")
    parser.add_argument("--prompt", help="AI prompt for background generation")
    parser.add_argument("--title-left", help="Title text top-left")
    parser.add_argument("--title-right", help="Title text top-right")
    parser.add_argument("--title-center", help="Title text centered at top")
    parser.add_argument("--subtitle", help="Subtitle text at bottom")
    parser.add_argument("--badge", help="Badge/pill text at bottom")
    parser.add_argument("--output", required=True, help="Output file path")
    parser.add_argument("--width", type=int, default=1080, help="Canvas width (default: 1080)")
    parser.add_argument("--height", type=int, default=1350, help="Canvas height (default: 1350)")
    parser.add_argument("--outline-width", type=int, default=8, help="Cutout outline width in px")
    parser.add_argument("--cutout-height", type=float, default=0.65, help="Cutout height ratio (0-1)")
    parser.add_argument("--text-depth", type=int, default=8, help="3D text extrusion depth")
    parser.add_argument("--title-size", type=int, default=110, help="Title font size")
    parser.add_argument("--face-color", default="255,230,50", help="Title face color R,G,B")
    parser.add_argument("--shadow-color", default="180,80,0", help="Title shadow color R,G,B")
    parser.add_argument("--gemini-model", default="gemini-2.5-flash-image", help="Gemini model name")

    args = parser.parse_args()

    face_color = parse_color(args.face_color)
    shadow_color = parse_color(args.shadow_color)
    tw, th = args.width, args.height

    # ---- Step 1: Background ----
    if args.background:
        canvas = Image.open(args.background).convert("RGBA")
        canvas = fit_and_crop(canvas, tw, th)
        print(f"📷 Background loaded: {args.background}", file=sys.stderr)
    elif args.prompt:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("ERROR: GEMINI_API_KEY required for --prompt. Set env var or use --background.", file=sys.stderr)
            sys.exit(1)
        bg = generate_background_gemini(args.prompt, api_key, args.gemini_model)
        canvas = fit_and_crop(bg, tw, th)
    else:
        # Plain gradient fallback
        canvas = Image.new("RGBA", (tw, th), (30, 20, 60, 255))
        draw_bg = ImageDraw.Draw(canvas)
        for y in range(th):
            r = int(30 + 40 * (y / th))
            g = int(20 + 20 * (y / th))
            b = int(60 + 120 * (y / th))
            draw_bg.line([(0, y), (tw, y)], fill=(r, g, b, 255))
        print("🎨 Using gradient fallback background", file=sys.stderr)

    # ---- Step 2: Composite cutout ----
    if args.cutout:
        cutout = Image.open(args.cutout).convert("RGBA")
        # Scale cutout
        cutout_h = int(th * args.cutout_height)
        cw_orig, ch_orig = cutout.size
        scale = cutout_h / ch_orig
        cutout = cutout.resize((int(cw_orig * scale), cutout_h), Image.LANCZOS)

        # Add outline
        outlined = add_outline(cutout, args.outline_width)

        # Position center-bottom
        cx = (tw - outlined.width) // 2
        cy = th - outlined.height - 20
        canvas.paste(outlined, (cx, cy), outlined)
        print(f"👤 Cutout composited ({outlined.size[0]}×{outlined.size[1]})", file=sys.stderr)

    # ---- Step 3: Text overlays ----
    font_path, font_idx = find_font()
    if not font_path:
        print("WARNING: No CJK font found. Text will use default font.", file=sys.stderr)
        title_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
        badge_font = ImageFont.load_default()
    else:
        title_font = ImageFont.truetype(font_path, args.title_size, index=font_idx)
        sub_font = ImageFont.truetype(font_path, 40, index=font_idx)
        badge_font = ImageFont.truetype(font_path, 30, index=font_idx)

    draw = ImageDraw.Draw(canvas)
    margin = 50

    if args.title_left:
        draw_3d_text(draw, (margin, 50), args.title_left, title_font,
                     face_color, shadow_color, args.text_depth)

    if args.title_right:
        bbox = draw.textbbox((0, 0), args.title_right, font=title_font)
        text_w = bbox[2] - bbox[0]
        draw_3d_text(draw, (tw - text_w - margin, 50), args.title_right, title_font,
                     face_color, shadow_color, args.text_depth)

    if args.title_center:
        bbox = draw.textbbox((0, 0), args.title_center, font=title_font)
        text_w = bbox[2] - bbox[0]
        draw_3d_text(draw, ((tw - text_w) // 2, 50), args.title_center, title_font,
                     face_color, shadow_color, args.text_depth)

    if args.subtitle:
        bbox = draw.textbbox((0, 0), args.subtitle, font=sub_font)
        text_w = bbox[2] - bbox[0]
        draw_3d_text(draw, ((tw - text_w) // 2, th - 150), args.subtitle, sub_font,
                     (255, 240, 100), (150, 60, 0), max(args.text_depth // 2, 2))

    if args.badge:
        bbox = draw.textbbox((0, 0), args.badge, font=badge_font)
        bw = bbox[2] - bbox[0]
        bh = bbox[3] - bbox[1]
        bx = (tw - bw) // 2
        by = th - 75
        draw.rounded_rectangle([bx - 30, by - 10, bx + bw + 30, by + bh + 10],
                               radius=22, fill=(50, 140, 210, 200))
        draw.text((bx, by), args.badge, font=badge_font, fill=(255, 255, 255, 255))

    # ---- Step 4: Save ----
    result = canvas.convert("RGB")
    result.save(args.output, quality=95)
    size_kb = os.path.getsize(args.output) // 1024
    print(f"✅ Cover saved: {args.output} ({size_kb}KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
