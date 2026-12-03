#!/usr/bin/env python3
"""Detect burned-in (hard) subtitles per shot and add a `subs` column (yes / no / unsure) to catalog/scenes/<id>.csv.

usage: nice -n 19 python3 WORK/storage/subs.py '/mnt/d/$JJFAD' <asset_id> [--debug-dir DIR]
Needs the proxy (proxy.py) and the shot list (scenes.py). Two frames per shot (40% and 70% in), read in ONE
sequential ffmpeg pass (5 fps, bottom 30%, gray), so it costs about as much as decoding the proxy once.
Detector (OpenCV, no OCR; tesseract is not installed): bright glyph blobs of letter size, each ringed by dark
outline pixels, that line up on one baseline, with enough of them, spanning enough width, roughly centred.
Shot label: yes if either frame has such a line, unsure if only a weak line, else no.
"""
import csv, os, subprocess, sys
import cv2
import numpy as np
from kitlib import cat, proxy_path

FPS = 5
CROP = 0.30            # bottom fraction of the frame
BRIGHT = 185           # white / yellow glyph (luma)
DARK = 85              # outline (luma)


def line_score(g, frame_h):
    """g: gray crop (bottom CROP of the frame). Returns (label, n_chars, outline_frac)."""
    H, W = g.shape
    # glyph pixels = bright pixels that sit next to dark ones (outline); bright sky / flashes without an edge drop out
    near_dark = cv2.dilate((g < DARK).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    mask = ((g >= BRIGHT) & (near_dark > 0)).astype(np.uint8)
    if mask.sum() < 30 or mask.mean() > 0.25:
        return 'no', 0, 0.0
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    dil = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    ring = ((dil > 0) & (mask == 0) & (g < DARK))
    hmin, hmax = 0.025 * frame_h, 0.09 * frame_h
    comps = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if not (hmin <= h <= hmax) or w > 7 * h or a < 10:
            continue
        ys, ye, xs, xe = max(0, y - 3), min(H, y + h + 3), max(0, x - 3), min(W, x + w + 3)
        rr = ring[ys:ye, xs:xe]
        ringall = ((dil[ys:ye, xs:xe] > 0) & (lab[ys:ye, xs:xe] != i) & (mask[ys:ye, xs:xe] == 0))
        # outline fraction: share of the pixels just around the glyph that are dark
        of = rr.sum() / max(1, ringall.sum())
        comps.append((x, y, w, h, of, 1 if w <= 1.6 * h else round(w / (0.55 * h))))   # merged letters count as several
    if len(comps) < 2:
        return 'no', len(comps), 0.0
    comps.sort(key=lambda c: c[1] + c[3] / 2)
    best = ('no', 0, 0.0)
    for c in comps:
        cy, ch = c[1] + c[3] / 2, c[3]
        line = [d for d in comps if abs(d[1] + d[3] / 2 - cy) < 0.6 * ch + 2 and 0.55 * ch <= d[3] <= 1.8 * ch]
        k = sum(d[5] for d in line)
        if k < 4:
            continue
        line.sort()
        xs0, xs1 = line[0][0], max(d[0] + d[2] for d in line)
        span = (xs1 - xs0) / W
        mid = (xs0 + xs1) / 2 / W
        gaps = [line[j + 1][0] - (line[j][0] + line[j][2]) for j in range(len(line) - 1)]
        tight = float(np.median(gaps)) < 1.2 * ch if gaps else True
        of = float(np.mean([d[4] for d in line]))
        bot_sd = float(np.std([d[1] + d[3] for d in line])) / ch
        if k >= 7 and len(line) >= 2 and span >= 0.15 and 0.2 <= mid <= 0.8 and tight and of >= 0.45 and bot_sd < 0.45:
            lab_ = 'yes'
        elif k >= 4 and span >= 0.08 and tight and of >= 0.3 and bot_sd < 0.6:
            lab_ = 'unsure'
        else:
            continue
        if (lab_ == 'yes', k) > (best[0] == 'yes', best[1]):
            best = (lab_, k, of)
    return best


def frames_at(proxy, times, w, h):
    """Return {t: gray crop} for the requested times from one 5 fps sequential decode."""
    ch = int(h * CROP) // 2 * 2
    vf = f'fps={FPS},crop={w}:{ch}:0:{h - ch},format=gray'
    p = subprocess.Popen(['nice', '-n', '19', 'ffmpeg', '-hide_banner', '-v', 'error', '-threads', '2', '-i', proxy, '-vf', vf,
                          '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
    want = {}
    for t in times:
        want.setdefault(int(round(t * FPS)), []).append(t)
    last, out, i, sz = max(want), {}, 0, w * ch
    while i <= last:
        buf = p.stdout.read(sz)
        if len(buf) < sz:
            break
        if i in want:
            fr = np.frombuffer(buf, np.uint8).reshape(ch, w)
            for t in want[i]:
                out[t] = fr
        i += 1
    p.kill(); p.wait()
    return out, i


def main():
    root, aid = sys.argv[1], sys.argv[2]
    dbg = sys.argv[sys.argv.index('--debug-dir') + 1] if '--debug-dir' in sys.argv else None
    px, sc = proxy_path(root, aid), cat(root, 'scenes', f'{aid}.csv')
    for f, how in ((px, 'proxy.py'), (sc, 'scenes.py')):
        if not os.path.exists(f):
            raise SystemExit(f'{aid}: missing {os.path.relpath(f, root)}; run {how} first')
    rows = list(csv.DictReader(open(sc, encoding='utf-8')))
    cap = cv2.VideoCapture(px); w, h = int(cap.get(3)), int(cap.get(4)); cap.release()
    pts = []
    for r in rows:
        s, e = float(r['start']), float(r['end'])
        pts.append((s + 0.4 * (e - s), s + 0.7 * (e - s)))
    fr, nread = frames_at(px, [t for p in pts for t in p], w, h)
    counts = {'yes': 0, 'no': 0, 'unsure': 0}
    for r, (t1, t2) in zip(rows, pts):
        labs = []
        for t in (t1, t2):
            g = fr.get(t)
            labs.append(line_score(g, h)[0] if g is not None else 'no')
        r['subs'] = 'yes' if 'yes' in labs else 'unsure' if 'unsure' in labs else 'no'
        counts[r['subs']] += 1
    cols = [c for c in rows[0] if c != 'subs'] + ['subs']
    with open(sc, 'w', newline='', encoding='utf-8') as fh:
        wr = csv.DictWriter(fh, fieldnames=cols); wr.writeheader(); wr.writerows(rows)
    n = len(rows)
    print(f'{aid}: subs yes {counts["yes"]} / unsure {counts["unsure"]} / no {counts["no"]} of {n} shots '
          f'({counts["yes"] / n:.0%} yes) -> {os.path.relpath(sc, root)}')


if __name__ == '__main__':
    main()
