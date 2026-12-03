#!/usr/bin/env python3
"""Reference analysis, T0 part (deliverable 5). Adds what the census lacks: exact cut times, flash/grey/red/black runs,
card boxes, words per shot. Reuses review/asset_audit/df_census/shots.csv (type/layout/face per row) instead of re-classifying.

Usage:  python tools/ref_analyze.py <video.mp4> <census_id e.g. v3> <out_dir> [--words words.json]
        python tools/ref_analyze.py <video.mp4> new <out_dir> --words words.json      (no census row for this video:
            shots = detected cuts, type/layout/face = "?"; writes shots_sheet.png (numbered mid frames) for ONE Haiku labelling
            pass with review/refs/PROMPT_label_shots.md, then tools/ref_label_merge.py fills type/layout/face)
Writes  <out_dir>/frames.json (per-frame stats at 60 fps), shots.json (census rows refined), cards_sheet.png (boxes drawn, for a
        visual check). Roles are added later by tools/ref_roles.py from <out_dir>/roles.json.

Measures (one decode at 540x960, stats on a 4x-downsampled copy):
  cut    HSV-histogram jump (chi-square) > 0.30, a local peak and >= 4x the local median (calibrated on v3: 46 cuts vs the census's 44;
         0.12-0.3 jumps were zoom/glitch motion). A cut within 0.03 s of a grey/red/white edge is tagged 'treatment' (same image, new look).
  red    a red run < 0.35 s at a cut = tint flash; a long red run = red content (e.g. Luffy's background)
  white  mean luma >= 185 (0-255)        grey  mean saturation < 14 and luma > 25        red  >= 30% of pixels R > G+40 and R > B+40
  black  mean luma < 22
  card   long straight edges: rows with a contiguous run >= 22% of the width of 3-px vertical steps > 30 (dilated for tilt;
         outside the caption band 42-54%); columns likewise (run >= 30% of the card height) inside those rows. Measured at row start+0.05 s, mid, end-0.05 s -> width %, centre y %, top/bottom %.
         Borderless cards over a similar background, or tilted cards, may not be found: conf says so.
"""
import argparse, csv, json, subprocess
from pathlib import Path
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('vid'); ap.add_argument('out'); ap.add_argument('--words')
ap.add_argument('--census', default=str(Path(__file__).resolve().parents[1] / 'review/asset_audit/df_census/shots.csv'))
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
W, H, FPS = 540, 960, 60

rows = [r for r in csv.DictReader(open(a.census)) if r['video'] == a.vid] if Path(a.census).exists() else []
NO_CENSUS = not rows
for r in rows:
    r['from'], r['to'] = float(r['from']), float(r['to'])
card_t = []  # (row index, t) sample times for card boxes
for i, r in enumerate(rows):
    if r['layout'] == 'CARD':
        d = r['to'] - r['from']
        card_t += [(i, 'start', r['from'] + min(0.05, d / 4)), (i, 'mid', (r['from'] + r['to']) / 2), (i, 'end', r['to'] - min(0.05, d / 4))]
want = {}
for i, k, t in card_t:
    want.setdefault(int(round(t * FPS)), []).append((i, k))


def _longest_runs(m):
    """longest run of True per row of a 2-D bool array"""
    out = np.zeros(m.shape[0], int)
    for y in range(m.shape[0]):
        r = m[y]
        if not r.any(): continue
        d = np.diff(np.r_[0, r.astype(np.int8), 0])
        out[y] = (np.where(d == -1)[0] - np.where(d == 1)[0]).max()
    return out


def card_box(g):
    g = cv2.GaussianBlur(g, (3, 3), 0).astype(np.int16)
    # horizontal card edges: 3-px vertical step, dilated vertically (tilt up to ~3 deg) and horizontally (small gaps)
    ey = np.zeros_like(g, bool); ey[2:-2] = np.abs(g[4:] - g[:-4]) > 30
    ey = cv2.dilate(ey.astype(np.uint8), np.ones((7, 5), np.uint8)) > 0
    rr = _longest_runs(ey)
    ys = [y for y in np.where(rr >= 0.22 * W)[0] if 0.02 * H < y < 0.98 * H and not (0.42 * H < y < 0.54 * H)]
    if len(ys) < 2 or ys[-1] - ys[0] < 0.08 * H:
        return None
    top, bot = int(ys[0]), int(ys[-1])
    ex = np.zeros_like(g, bool); ex[:, 2:-2] = np.abs(g[:, 4:] - g[:, :-4]) > 30
    ex = cv2.dilate(ex[top:bot].astype(np.uint8), np.ones((5, 7), np.uint8)) > 0
    cr = _longest_runs(ex.T)
    xs = [x for x in np.where(cr >= 0.3 * (bot - top))[0] if 0.02 * W < x < 0.98 * W]
    left, right = (int(xs[0]), int(xs[-1])) if len(xs) >= 2 and xs[-1] - xs[0] > 0.2 * W else (0, W)
    return {'top%': round(100 * top / H, 1), 'bottom%': round(100 * bot / H, 1), 'cy%': round(50 * (top + bot) / H, 1),
            'h%': round(100 * (bot - top) / H, 1), 'w%': round(100 * (right - left) / W, 1), 'cx%': round(50 * (left + right) / W, 1),
            'conf': 'edges4' if (left, right) != (0, W) else 'edges2(full-width?)'}


proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', a.video, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                        stdout=subprocess.PIPE)
stats, prev_h, boxes, thumbs = [], None, {}, {}
n = 0
while True:
    buf = proc.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    s = f[::4, ::4]
    hsv = cv2.cvtColor(s, cv2.COLOR_RGB2HSV)
    luma = float((0.299 * s[..., 0] + 0.587 * s[..., 1] + 0.114 * s[..., 2]).mean())
    r, g_, b = (s[..., k].astype(np.int16) for k in range(3))
    red = float(((r > g_ + 40) & (r > b + 40)).mean())
    h = cv2.calcHist([hsv], [0, 1, 2], None, [16, 4, 4], [0, 180, 0, 256, 0, 256]).ravel()
    h /= h.sum() + 1e-9
    d = float(0.5 * (((h - prev_h) ** 2) / (h + prev_h + 1e-9)).sum()) if prev_h is not None else 0.0
    prev_h = h
    stats.append({'t': round(n / FPS, 4), 'luma': round(luma, 1), 'sat': round(float(hsv[..., 1].mean()), 1), 'red': round(red, 3), 'hist': round(d, 4)})
    if n in want:
        gray = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        for i, k in want[n]:
            boxes.setdefault(i, {})[k] = card_box(gray)
            if k == 'mid':
                thumbs[i] = (f.copy(), boxes[i][k])
    n += 1
proc.wait()

# cuts
hd = np.array([x['hist'] for x in stats])
dur = len(stats) / FPS
cuts = []
for i in range(1, len(hd) - 1):
    loc = np.median(hd[max(0, i - 15):i + 15])
    if hd[i] >= hd[i - 1] and hd[i] >= hd[i + 1] and hd[i] > 0.30 and hd[i] >= 4 * max(loc, 0.01):
        cuts.append(round(stats[i]['t'], 3))


def runs(pred, kind, min_frames=2):
    res, start = [], None
    for i, x in enumerate(stats + [None]):
        ok = x is not None and pred(x)
        if ok and start is None: start = i
        if not ok and start is not None:
            if i - start >= min_frames:
                seg = stats[start:i]
                res.append({'kind': kind, 'from': seg[0]['t'], 'to': round(seg[-1]['t'] + 1 / FPS, 3),
                            'peak': {'luma': max(y['luma'] for y in seg), 'sat': min(y['sat'] for y in seg), 'red': max(y['red'] for y in seg)}})
            start = None
    return res
events = (runs(lambda x: x['luma'] >= 185, 'white') + runs(lambda x: x['sat'] < 14 and x['luma'] > 25, 'grey', 3) +
          runs(lambda x: x['red'] >= 0.30, 'red') + runs(lambda x: x['luma'] < 22, 'black', 3))
events.sort(key=lambda e: e['from'])

words = json.loads(Path(a.words).read_text()) if a.words else []
if NO_CENSUS:   # shots = segments between hard cuts; a second (cheap) pass grabs each mid frame for card boxes + the label sheet
    bounds = [0.0] + [c for c in cuts if c > 0.05] + [dur]
    rows = [{'from': f0, 'to': t1, 'type': '?', 'layout': '?', 'face': '?', 'what': ''} for f0, t1 in zip(bounds, bounds[1:]) if t1 - f0 > 0.03]
    for i, r in enumerate(rows):
        boxes[i] = {}
        for k, t in (('start', r['from'] + min(0.05, (r['to'] - r['from']) / 4)), ('mid', (r['from'] + r['to']) / 2), ('end', r['to'] - min(0.05, (r['to'] - r['from']) / 4))):
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', a.video, '-frames:v', '1', '-vf', f'scale={W}:{H}',
                                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            if len(raw) < W * H * 3: continue
            f = np.frombuffer(raw[:W * H * 3], np.uint8).reshape(H, W, 3)
            boxes[i][k] = card_box(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY))
            if k == 'mid': thumbs[i] = (f.copy(), boxes[i][k])
shots = []
for i, r in enumerate(rows):
    snap = lambda t: min(cuts, key=lambda c: abs(c - t)) if cuts and min(abs(c - t) for c in cuts) <= 0.3 else t
    f0 = 0.0 if r['from'] == 0 else snap(r['from']); t1 = dur if i == len(rows) - 1 else snap(r['to'])
    hard_cut = any(abs(c - f0) < 0.02 for c in cuts)
    edges = [e[k] for e in events for k in ('from', 'to')]
    treatment = hard_cut and any(abs(x - f0) < 0.035 for x in edges)
    ev = [e for e in events if e['to'] > f0 - 0.25 and e['from'] < t1]
    ws = [k for k, w in enumerate(words) if w['s'] < t1 and w['e'] > f0]
    shots.append({'i': i, 'from': round(f0, 3), 'to': round(t1, 3), 'dur': round(t1 - f0, 3),
                  'census': {'from': r['from'], 'to': r['to']}, 'cutIn': ('treatment' if treatment else 'cut') if hard_cut else 'none (caption split or soft change)',
                  'type': r['type'], 'layout': r['layout'], 'face': r['face'], 'what': r['what'],
                  'events': [{**e, 'rel': round(e['from'] - f0, 3)} for e in ev],
                  'card': boxes.get(i), 'words': [ws[0], ws[-1]] if ws else None,
                  'text': ' '.join(words[k]['word'] for k in ws) if ws else ''})

(out / 'frames.json').write_text(json.dumps(stats))
(out / 'shots.json').write_text(json.dumps({'video': a.video, 'census': a.vid, 'duration': round(dur, 3), 'fps_measured': FPS,
                                            'cuts': cuts, 'events': events, 'shots': shots}, indent=1, ensure_ascii=False))
# visual check sheet: every CARD row's mid frame with its box
tiles = []
for i in sorted(thumbs):
    f, b = thumbs[i]
    im = cv2.cvtColor(f, cv2.COLOR_RGB2BGR)
    if b:
        x0, x1 = int((b['cx%'] - b['w%'] / 2) * W / 100), int((b['cx%'] + b['w%'] / 2) * W / 100)
        cv2.rectangle(im, (x0, int(b['top%'] * H / 100)), (x1, int(b['bottom%'] * H / 100)), (0, 0, 255), 6)
    cv2.putText(im, f'{i} {shots[i]["from"]:.2f}', (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (0, 255, 255), 5)
    tiles.append(cv2.resize(im, (180, 320)))
if tiles:
    while len(tiles) % 10: tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[k:k + 10]) for k in range(0, len(tiles), 10)])
    cv2.imwrite(str(out / ('shots_sheet.png' if NO_CENSUS else 'cards_sheet.png')), sheet)
print(f'{a.vid}: {len(stats)} frames, {len(cuts)} cuts, {len(events)} events, {len(shots)} shots, {len(boxes)} card rows -> {out}')
