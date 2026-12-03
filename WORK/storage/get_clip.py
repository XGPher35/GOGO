#!/usr/bin/env python3
"""Cut an exact range from an asset's MASTER (never the proxy) for use in a Short.

usage: python3 WORK/storage/get_clip.py '/mnt/d/$JJFAD' sbr_e01 24:35.5 24:37.1 OUT.mp4 [--audio] [--no-delogo]
   or: python3 WORK/storage/get_clip.py '/mnt/d/$JJFAD' clip:<clip_id> OUT.mp4   (range from catalog/clips.csv)
Re-encodes H.264 CRF 16 (frame-accurate). Assets flagged with the animepahe watermark get delogo automatically.
Importable: from get_clip import get_clip.
"""
import csv, os, subprocess, sys
from kitlib import FFMPEG, cat, master_path, parse_ts


def get_clip(root, aid, start, end, out, audio=False, delogo=True):
    src, a = master_path(root, aid)
    s, e = parse_ts(start), parse_ts(end)
    vf = []
    if delogo and 'animepahe' in a.get('watermark', ''):
        k = int(a.get('width') or 1920) / 1920          # logo box measured on 1080p, scaled to this master
        vf.append(f'delogo=x={int(12 * k)}:y={int(6 * k)}:w={int(210 * k)}:h={int(52 * k)}')
    cmd = FFMPEG + ['-ss', f'{s:.3f}', '-i', src, '-t', f'{e - s:.3f}'] + (['-vf', ','.join(vf)] if vf else []) + \
          ['-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-threads', '2'] + \
          (['-c:a', 'aac', '-b:a', '160k'] if audio else ['-an']) + [out]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run(cmd, check=True)
    return out


if __name__ == '__main__':
    root = sys.argv[1]
    flags = {x for x in sys.argv if x.startswith('--')}
    pos = [x for x in sys.argv[2:] if not x.startswith('--')]
    if pos[0].startswith('clip:'):
        cid = pos[0][5:]
        c = next(r for r in csv.DictReader(open(cat(root, 'clips.csv'), encoding='utf-8')) if r['clip_id'] == cid)
        aid, st, en, out = c['asset_id'], c['start'], c['end'], pos[1]
    else:
        aid, st, en, out = pos[:4]
    get_clip(root, aid, st, en, out, audio='--audio' in flags, delogo='--no-delogo' not in flags)
    print(f'{out}: {os.path.getsize(out) / 1e6:.1f} MB')
