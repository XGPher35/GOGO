#!/usr/bin/env python3
"""Machine shot list: detect scene cuts on the proxy (or master) and save one tiny thumbnail per shot.

usage: python3 WORK/storage/scenes.py '/mnt/d/$JJFAD' sbr_e09 [--threshold 0.3]
Writes catalog/scenes/<asset_id>.csv (shot, start, end, dur, thumb) and catalog/previews/<asset_id>/s####.jpg.
The clipping session then works from this list: approve/merge shots and add tags into catalog/clips.csv.
"""
import csv, os, re, subprocess, sys
from kitlib import cat, master_path, proxy_path

root, aid = sys.argv[1], sys.argv[2]
thr = float(sys.argv[sys.argv.index('--threshold') + 1]) if '--threshold' in sys.argv else 0.3
src, a = master_path(root, aid)
px = proxy_path(root, aid)
inp = px if os.path.exists(px) else src
dur = float(a.get('duration_s') or 0) or float(subprocess.run(
    ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', inp], capture_output=True, text=True).stdout)
prev = cat(root, 'previews', aid)
os.makedirs(prev, exist_ok=True)
os.makedirs(cat(root, 'scenes'), exist_ok=True)
# one pass: frame 0 + every frame whose scene score passes the threshold, thumbnailed at 160 px wide
vf = f"select='eq(n\\,0)+gt(scene\\,{thr})',showinfo,scale=160:-2"
p = subprocess.run(['nice', '-n', '19', 'ffmpeg', '-hide_banner', '-threads', '2', '-i', inp, '-vf', vf, '-fps_mode', 'vfr',
                    '-q:v', '5', os.path.join(prev, 's%04d.jpg'), '-y'], capture_output=True, text=True)
starts = [float(m) for m in re.findall(r'pts_time:([0-9.]+)', p.stderr)]
if not starts:
    raise SystemExit(p.stderr[-800:])
rows = []
for i, s in enumerate(starts):
    e = starts[i + 1] if i + 1 < len(starts) else dur
    rows.append({'shot': i + 1, 'start': round(s, 3), 'end': round(e, 3), 'dur': round(e - s, 3),
                 'thumb': os.path.relpath(os.path.join(prev, f's{i + 1:04d}.jpg'), root)})
out = cat(root, 'scenes', f'{aid}.csv')
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
clips = cat(root, 'clips.csv')
if not os.path.exists(clips):
    with open(clips, 'w', newline='', encoding='utf-8') as fh:
        csv.writer(fh).writerow(['clip_id', 'asset_id', 'start', 'end', 'characters', 'part', 'emotion', 'shot_type',
                                 'motion', 'text_on_screen', 'watermark', 'tags', 'preview', 'used_in', 'added_by'])
print(f'{aid}: {len(rows)} shots from {"proxy" if inp == px else "master"} -> {os.path.relpath(out, root)} '
      f'(median {sorted(r["dur"] for r in rows)[len(rows) // 2]:.1f}s)')
