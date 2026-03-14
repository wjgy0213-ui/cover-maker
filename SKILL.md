---
name: cover-maker
description: Generate social media cover images with AI backgrounds and photo compositing. Supports AI-generated backgrounds (Gemini), person cutout compositing with outline effects, 3D extruded text overlays, and multi-layout options. Use when creating thumbnails, cover images, or promotional graphics for XHS/YouTube/Instagram/TikTok. Triggers on phrases like "make a cover", "generate cover image", "create thumbnail", "封面图", "生成封面".
---

# Cover Maker

Generate professional cover images by compositing AI-generated backgrounds with real photos and styled text overlays.

## Workflow

1. **Prepare cutout** — Extract person from photo (rembg or manual)
2. **Generate background** — AI-generated scene via Gemini Image API
3. **Composite** — Layer cutout onto background with outline effect
4. **Add text** — 3D extruded title text + subtitle + badge
5. **Export** — Save at platform-specific dimensions

## Quick Start

```bash
# Full pipeline: generate background + composite + text
python3 scripts/cover_maker.py \
  --cutout path/to/person_cutout.png \
  --prompt "Epic army of photorealistic 3D red lobsters in military formation, cinematic lighting, deep bokeh" \
  --title-left "一人公司" \
  --title-right "AI军团" \
  --subtitle "一个人 + AI = 无限可能" \
  --badge "OpenClaw" \
  --output cover_final.png

# Use existing background image
python3 scripts/cover_maker.py \
  --cutout path/to/person_cutout.png \
  --background path/to/bg.png \
  --title-left "标题" \
  --output cover.png

# Background only (no person)
python3 scripts/cover_maker.py \
  --prompt "Cyberpunk city at night, neon lights, rain" \
  --title-center "我的频道" \
  --output bg_cover.png
```

## Parameters

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `--cutout` | No | None | Path to person cutout PNG (transparent bg) |
| `--background` | No | None | Path to existing background image |
| `--prompt` | No | None | AI prompt for background generation (requires GEMINI_API_KEY) |
| `--title-left` | No | None | Title text positioned top-left |
| `--title-right` | No | None | Title text positioned top-right |
| `--title-center` | No | None | Title text centered at top |
| `--subtitle` | No | None | Subtitle text at bottom |
| `--badge` | No | None | Badge/pill text at very bottom |
| `--output` | Yes | — | Output file path |
| `--width` | No | 1080 | Canvas width |
| `--height` | No | 1350 | Canvas height (1350=XHS, 1920=Story, 720=YT) |
| `--outline-width` | No | 8 | White outline width around cutout (px) |
| `--cutout-height` | No | 0.65 | Cutout height as ratio of canvas |
| `--text-depth` | No | 8 | 3D text extrusion depth (px) |
| `--title-size` | No | 110 | Title font size |
| `--face-color` | No | 255,230,50 | Title text face color (R,G,B) |
| `--shadow-color` | No | 180,80,0 | Title text shadow/depth color (R,G,B) |
| `--gemini-model` | No | gemini-2.5-flash-image | Gemini model for image generation |

## Platform Presets

| Platform | Dimensions | Notes |
|----------|-----------|-------|
| XHS (小红书) | 1080×1350 | Default, 4:5 ratio |
| Instagram Story | 1080×1920 | 9:16 ratio |
| YouTube Thumbnail | 1280×720 | 16:9 ratio |
| TikTok | 1080×1920 | 9:16 ratio |

## Environment

- `GEMINI_API_KEY` — Required for AI background generation. Falls back to `--background` if not set.

## Dependencies

- Python 3.8+
- Pillow (PIL)
- requests (for Gemini API)
- rembg (optional, for cutout extraction)

## Text Styling

The 3D text effect uses multi-layer extrusion:
1. Shadow layers (depth gradient from dark to medium)
2. Dark outline ring (3px)
3. Face color on top

Customize colors via `--face-color` and `--shadow-color` (comma-separated RGB).

## Tips

- For best cutout quality, use `rembg` or a pre-made transparent PNG
- Keep title text short (2-4 Chinese chars per side) to avoid overlap
- AI backgrounds work best with specific, visual scene descriptions
- Use `--cutout-height 0.5` for YouTube thumbnails to leave more room for text
