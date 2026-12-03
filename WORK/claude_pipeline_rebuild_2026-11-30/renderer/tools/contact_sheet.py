#!/usr/bin/env python3
"""Labelled contact sheets from an export (one decode pass).
  python tools/contact_sheet.py <export.mp4> <out_prefix> --start S --end E --step T [--frames a,b,c] [--cols 10] [--rows 3] [--fps 30]
Each tile is 216x384 and labelled with the output time and output frame number."""
import argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('export'); ap.add_argument('prefix')
ap.add_argument('--start', type=float, default=0); ap.add_argument('--end', type=float, default=None)
ap.add_argument('--step', type=float, default=0.25); ap.add_argument('--frames', default=None)
ap.add_argument('--cols', type=int, default=10); ap.add_argument('--rows', type=int, default=3)
ap.add_argument('--fps', type=int, default=30); ap.add_argument('--max-frame', type=int, default=None)
a = ap.parse_args()
TW, TH = 216, 384
if a.frames:
    want = [int(x) for x in a.frames.split(',')]
else:
    n = int(round((a.end - a.start) / a.step)) + 1
    want = sorted({int(round((a.start + i * a.step) * a.fps)) for i in range(n)})
if a.max_frame is not None:
    want = [f for f in want if f <= a.max_frame]
# stream every frame at tile size and keep the wanted ones (a long select= expression overflows ffmpeg)
proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', a.export, '-vf', f'scale={TW}:{TH}', '-fps_mode', 'passthrough',
                         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wanted, imgs, n = set(want), [], 0
while True:
    buf = proc.stdout.read(TW * TH * 3)
    if len(buf) < TW * TH * 3:
        break
    if n in wanted:
        imgs.append(np.frombuffer(buf, np.uint8).reshape(TH, TW, 3))
    n += 1
proc.wait()
want = [f for f in want if f < n]
assert len(imgs) == len(want), (len(imgs), len(want))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
per = a.cols * a.rows
outs = []
for si in range(0, len(want), per):
    chunk = list(zip(want[si:si + per], imgs[si:si + per]))
    rows = (len(chunk) + a.cols - 1) // a.cols
    sheet = Image.new('RGB', (a.cols * (TW + 2), rows * (TH + 2)), (32, 32, 32))
    for k, (f, im) in enumerate(chunk):
        tile = Image.fromarray(im)
        d = ImageDraw.Draw(tile)
        label = f'{f / a.fps:.2f}s f{f}'
        d.rectangle([0, 0, d.textlength(label, font=font) + 10, 26], fill=(0, 0, 0))
        d.text((5, 3), label, font=font, fill=(255, 255, 255))
        sheet.paste(tile, ((k % a.cols) * (TW + 2), (k // a.cols) * (TH + 2)))
    out = f'{a.prefix}_{si // per + 1}.png'
    sheet.save(out, optimize=True)
    outs.append(out)
print('\n'.join(outs))
