#!/usr/bin/env python3
"""Luma guard: flag export frames that are dark (<threshold mean luma, 0-1) while the source
footage at that moment is not. Usage:
  python tools/luma_guard.py <plan.json> <export.mp4> <out.json> [--step 0.2] [--threshold 0.10] [--max-frame N]
Export luma = min(whole-frame mean, "picture" mean). The picture mean masks the rows covered by an
active source/quote strip and the caption band, because a white card can lift the whole-frame mean
above the threshold while the footage behind it is near black.
Source luma = mean luma of the visible cover region of the top full-screen layer (base/backdrop,
or the thumbnail) at the matching SOURCE frame, before any blur/dim/overlay."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('plan'); ap.add_argument('export'); ap.add_argument('out')
ap.add_argument('--step', type=float, default=0.2); ap.add_argument('--threshold', type=float, default=0.10)
ap.add_argument('--max-frame', type=int, default=None)
a = ap.parse_args()
plan = json.loads(Path(a.plan).read_text())
fps, sp, W, H = plan['fps'], plan['speed'], plan['width'], plan['height']
pub = Path(plan['publicDir'])
every = max(1, round(a.step * fps))
sw, sh = 54, 96
raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', a.export, '-vf',
    f"select='not(mod(n\\,{every}))',scale={sw}:{sh},format=gray", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'])
frames = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw)
layers = [L for b in plan['beats'] for L in b['layers'] if L['track'] in ('base', 'backdrop')]

def cover_box(L, f):
    a_ = L['asset']; cw, ch = a_['mediaW'], a_['mediaH']
    m = L['motion']; span = max(1, L['to'] - 1 - L['from'])
    t = min(1, max(0, (min(f, L['to'] - 1) - L['from']) / span))
    s = max(W / cw, H / ch) * (m['scaleFrom'] + (m['scaleTo'] - m['scaleFrom']) * t)
    vw, vh = W / s, H / s
    x0 = min(max(0, cw * L['layout']['anchorX'] - vw / 2), cw - vw); y0 = min(max(0, ch * L['layout']['anchorY'] - vh / 2), ch - vh)
    return x0, y0, vw, vh

def source_luma(f):
    th = plan['thumbnail']
    if th['fromFrame'] <= f < th['toFrame']:
        return float(np.asarray(Image.open(pub / th['src']).convert('L')).mean() / 255), th['src']
    act = [L for L in layers if L['from'] <= f < L['to']]
    if not act:
        return None, None
    L = max(act, key=lambda L: (L['z'], L['from']))
    x0, y0, vw, vh = cover_box(L, f)
    src = pub / L['asset']['src']
    if L['asset']['kind'] == 'image':
        im = Image.open(src).convert('L').crop((int(x0), int(y0), int(x0 + vw), int(y0 + vh)))
        return float(np.asarray(im).mean() / 255), L['asset']['src']
    ts = L['asset']['clipIn'] + (f - L['from']) / fps * L['asset']['rate']
    r = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', f'{ts:.3f}', '-i', str(src), '-frames:v', '1', '-vf',
        f'crop={int(vw)}:{int(vh)}:{int(x0)}:{int(y0)},scale=54:96,format=gray', '-f', 'rawvideo', '-'])
    return float(np.frombuffer(r, np.uint8).mean() / 255), f"{L['asset']['src']}@{ts:.2f}s"

samples, flagged, dark_ok = [], [], []
STRIP_H = {'source': 190, 'quote': 330}
cs = plan['captions']['style']
cap_band = (cs['baselineY'] - 130, cs['baselineY'] + 25)

def picture_mean(fr, f):
    keep = np.ones(sh, bool)
    rows = [cap_band] + [(st['y'], st['y'] + STRIP_H[st['kind']]) for st in plan['strips'] if st['from'] <= f < st['to']]
    for y0, y1 in rows:
        keep[int(y0 / H * sh):int(np.ceil(y1 / H * sh))] = False
    return float(fr[keep].mean() / 255) if keep.any() else float(fr.mean() / 255)

for i, fr in enumerate(frames):
    n = i * every
    if a.max_frame is not None and n > a.max_frame:
        break
    whole = float(fr.mean() / 255)
    pic = picture_mean(fr, n * sp)
    lum = min(whole, pic)
    rec = {'out_frame': n, 'out_s': round(n / fps, 2), 'src_frame': round(n * sp, 2), 'luma': round(lum, 4),
           'whole_frame_luma': round(whole, 4), 'picture_luma': round(pic, 4)}
    if lum < a.threshold:
        sl, what = source_luma(n * sp)
        rec.update(source_luma=None if sl is None else round(sl, 4), source=what)
        (flagged if (sl is not None and sl >= a.threshold) else dark_ok).append(rec)
    samples.append(rec)
res = {'export': a.export, 'step_s': a.step, 'threshold': a.threshold, 'samples': len(samples),
       'min_luma': min(s['luma'] for s in samples), 'mean_luma': round(float(np.mean([s['luma'] for s in samples])), 4),
       'flagged_dark_but_source_brighter': flagged, 'dark_in_source_ok': dark_ok,
       'verdict': 'PASS' if not flagged else f'FLAG ({len(flagged)} frames)', 'luma_by_sample': samples}
Path(a.out).write_text(json.dumps(res, indent=1) + '\n')
print(f"luma guard: {res['verdict']}  samples={len(samples)} min={res['min_luma']} mean={res['mean_luma']} dark_ok={len(dark_ok)}")
