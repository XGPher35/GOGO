#!/usr/bin/env python3
"""face_scan.py: find anime faces in a clip (free: OpenCV + lbpcascade_animeface, MIT).

Usage:  python tools/face_scan.py <clip.mp4|image> [--step 0.2]
Prints, every --step seconds: number of faces, and the biggest face's centre as fractions (x, y) and its height
as a fraction of the frame. Then a suggestion:
  - the longest run with a face  -> clipIn
  - the median face centre       -> anchorX / anchorY for a 9:16 'cover' crop
  - FACELESS warning when no face appears in ≥60% of samples
Works on anime AND manga panels (the cascade was trained on anime-style faces). Misses: extreme profiles, backs of heads,
masked or tiny faces, and non-human Stands (expected).
"""
import argparse, statistics, sys
from pathlib import Path
import cv2
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--step', type=float, default=0.2); a = ap.parse_args()
det = cv2.CascadeClassifier(str(Path(__file__).with_name('models') / 'lbpcascade_animeface.xml'))
def faces(img):
    # two passes: 640 px wide (normal shots) and 200 px wide (extreme close-ups, where the face fills the frame)
    h, w = img.shape[:2]; out = []
    for W_ in (640, 200):
        s = W_ / w
        g = cv2.equalizeHist(cv2.cvtColor(cv2.resize(img, (W_, int(h * s))), cv2.COLOR_BGR2GRAY))
        f = det.detectMultiScale(g, scaleFactor=1.08, minNeighbors=4 if W_ == 640 else 3, minSize=(40, 40) if W_ == 640 else (24, 24))
        out += [((x + fw / 2) / W_, (y + fh / 2) / (h * s), fh / (h * s)) for x, y, fw, fh in f]
        if out: break
    return out
cap = cv2.VideoCapture(a.src); fps = cap.get(cv2.CAP_PROP_FPS) or 0; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
samples = []
if fps <= 1:  # still image
    samples.append((0.0, faces(cv2.imread(a.src))))
else:
    t = 0.0
    while t < n / fps:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, img = cap.read()
        if not ok: break
        samples.append((t, faces(img))); t += a.step
for t, f in samples:
    big = max(f, key=lambda z: z[2]) if f else None
    print(f'{t:5.1f}s  faces={len(f)}' + (f'  biggest x={big[0]:.2f} y={big[1]:.2f} h={big[2]:.2f}' if big else ''))
hit = [bool(f) for _, f in samples]
best, cur, start, bs = 0, 0, 0, 0
for i, h in enumerate(hit):
    cur = cur + 1 if h else 0
    if cur == 1: start = i
    if cur > best: best, bs = cur, start
xs = [max(f, key=lambda z: z[2])[0] for _, f in samples if f]; ys = [max(f, key=lambda z: z[2])[1] for _, f in samples if f]
print(f'\nface in {sum(hit)}/{len(hit)} samples', end='')
if xs: print(f'; longest face run from {samples[bs][0]:.1f}s ({best * a.step:.1f}s long) → clipIn {samples[bs][0]:.1f}; anchorX≈{statistics.median(xs):.2f} anchorY≈{statistics.median(ys):.2f}')
else: print()
if sum(hit) < 0.4 * len(hit): print('FACELESS: pick another clip or moment', file=sys.stderr)
