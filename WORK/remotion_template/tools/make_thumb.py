"""Thumbnail = text-free plate (cover-cropped to 1080x1920) + stacked red lettering with a dark outline (Fermi #35/#46 style).
usage: make_thumb.py PLATE OUT "LINE 1" "LINE 2" [--cy 1080]"""
import sys, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]; ci = args.index('--cy') if '--cy' in args else None; cy_val = args[ci + 1] if ci is not None else None
if ci is not None: del args[ci:ci + 2]
plate, out, lines = args[0], args[1], args[2:]
cy = int(cy_val) if cy_val else 1080
f = TTFont(ROOT / 'public/fonts/montserrat-latin-800-normal.woff2'); f.flavor = None; buf = io.BytesIO(); f.save(buf); buf.seek(0)
im = Image.open(plate).convert('RGB'); s = max(1080 / im.width, 1920 / im.height)
im = im.resize((round(im.width * s), round(im.height * s))); l, t = (im.width - 1080) // 2, (im.height - 1920) // 2
im = im.crop((l, t, l + 1080, t + 1920)); im.save(Path(out).with_name(Path(out).stem + '_plate.jpg'), quality=92)
d = ImageDraw.Draw(im); size = 250
while True:
    font = ImageFont.truetype(io.BytesIO(buf.getvalue()), size)
    if max(d.textlength(x, font=font) for x in lines) <= 960 or size < 120: break
    size -= 6
lh = int(size * 1.0); y = cy - lh * len(lines) // 2
for x in lines:
    w = d.textlength(x, font=font); d.text(((1080 - w) / 2, y), x, font=font, fill=(255, 0, 0), stroke_width=16, stroke_fill=(60, 21, 28)); y += lh
im.save(out); print(out, size)
