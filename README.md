# Cover Maker

AI-powered social media cover image generator. Composites AI-generated backgrounds with real photos and 3D extruded text overlays.

## Features
- 🎨 AI background generation (Gemini Image API)
- 👤 Person cutout compositing with white outline
- 🔤 3D extruded text overlays (customizable colors/depth)
- 📐 Multi-platform presets (XHS/Instagram/YouTube/TikTok)

## Usage

```bash
python3 scripts/cover_maker.py \
  --cutout person.png \
  --prompt "Epic lobster army, cinematic lighting" \
  --title-left "一人公司" \
  --title-right "AI军团" \
  --subtitle "一个人 + AI = 无限可能" \
  --output cover.png
```

## Requirements
- Python 3.8+
- Pillow, requests
- GEMINI_API_KEY (for AI backgrounds)

## Install as OpenClaw Skill
```bash
openclaw skill install cover-maker.skill
```
