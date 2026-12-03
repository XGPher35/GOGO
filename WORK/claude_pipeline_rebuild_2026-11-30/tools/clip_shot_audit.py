#!/usr/bin/env python3
"""Non-destructive audit: find clips that contain more than one shot (cuts, dissolves, flashes).

Why: the clip bank's scene pass (fps 12, scene>0.32) misses dissolves and flash transitions, so one
"clip" can hold several shots while its preview shows only one (e.g. OP3 clip fddcb… = DIO vines, then
seated Jotaro from ~1.2 s). Bank timestamps themselves are correct (cut vs source PSNR ~48 dB).

Method: sample 4 fps at 32x18 RGB; distance between frames 0.5 s apart; a shot boundary is a local peak
above THRESH. Output: CSV of clip_id, path, seconds, boundaries (s), segment ranges. Reads only.

Usage: python clip_shot_audit.py [--only-source SUBSTR] [--files a.mp4 b.mp4]
"""
import argparse, csv, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path('/mnt/d/$JJFAD')
BANK = ROOT / 'library/clips/_bank'
OUT = Path(__file__).resolve().parents[1] / 'review/clip_shot_audit.csv'
FPS, GAP, THRESH = 4, 2, 0.12  # GAP samples = 0.5 s; calibrated on OP3 clips


def frames(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-an', '-vf', f'fps={FPS},scale=32:18',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 18 * 32 * 3).astype(np.float32) / 255


def boundaries(p):
    f = frames(p)
    if len(f) <= GAP: return [], len(f) / FPS
    d = np.array([np.abs(f[i + GAP] - f[i]).mean() for i in range(len(f) - GAP)])
    out = []
    for i in range(len(d)):
        if d[i] > THRESH and d[i] == d[max(0, i - GAP):i + GAP + 1].max():
            t = round((i + GAP / 2) / FPS, 2)
            if not out or t - out[-1] > 0.5: out.append(t)
    return out, len(f) / FPS


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--only-source', default=''); ap.add_argument('--files', nargs='*')
    a = ap.parse_args()
    if a.files:
        for f in a.files:
            b, dur = boundaries(Path(f)); print(Path(f).name, f'{dur:.1f}s', 'boundaries:', b)
        return
    rows = [r for r in csv.DictReader(open(BANK / 'clips.csv', encoding='utf-8'))
            if r['clip_path'] and a.only_source in r['source']]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['clip_id', 'clip_path', 'seconds', 'n_shots', 'boundaries_s', 'segments_s', 'title'])
        multi = 0
        for r in rows:
            p = ROOT / r['clip_path']
            if not p.exists(): continue
            b, dur = boundaries(p)
            edges = [0.0] + b + [round(dur, 2)]
            segs = ';'.join(f'{x:.2f}-{y:.2f}' for x, y in zip(edges, edges[1:]))
            w.writerow([r['clip_id'], r['clip_path'], f'{dur:.2f}', len(b) + 1, ' '.join(map(str, b)), segs, r['title']])
            multi += bool(b)
    print(f'{len(rows)} clips audited, {multi} contain >1 shot -> {OUT}')


if __name__ == '__main__':
    sys.exit(main())
