#!/usr/bin/env python3
"""Download from YouTube once, with safe names, into the library (yt-dlp wrapper).

usage: python3 WORK/storage/fetch.py '/mnt/d/$JJFAD' URL [URL ...] [--max 1080]
       python3 WORK/storage/fetch.py '/mnt/d/$JJFAD' URL --section 14:35-14:40   # only those seconds
Full downloads -> library/sources/youtube/<id>_<title>.mp4, skipped if the ID is already in catalog/yt_archive.txt
(the archive is seeded from catalog/assets.csv, so nothing already held is fetched again).
Sections -> library/sources/youtube/sections/<id>_<start>-<end>.mp4 (not added to the archive).
Run build_catalog.py afterwards to add new files to assets.csv.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import os, re, subprocess, sys
from kitlib import cat, load_assets

root = sys.argv[1]
mx = sys.argv[sys.argv.index('--max') + 1] if '--max' in sys.argv else '1080'
sec = sys.argv[sys.argv.index('--section') + 1] if '--section' in sys.argv else None
urls = [u for u in sys.argv[2:] if u.startswith('http')]
arch = cat(root, 'yt_archive.txt')
held = {a['youtube_id'] for a in load_assets(root).values() if a.get('youtube_id')}
have = set(open(arch).read().split()) if os.path.exists(arch) else set()
with open(arch, 'a') as fh:
    for i in sorted(held):
        if i not in have:
            fh.write(f'youtube {i}\n')
lib = fr_paths.at(root).youtube
base = ['nice', '-n', '19', 'yt-dlp', '--ignore-config', '--no-playlist', '--restrict-filenames', '--js-runtimes', 'node',
        '--no-update',
        # plain-HTTPS formats only: HLS (m3u8) video streams come out audio-only when cut with --download-sections
        '-f', f'bv*[height<={mx}][protocol=https]+ba[protocol=https]/b[height<={mx}][protocol=https]/bv*[height<={mx}]+ba/b',
        '--merge-output-format', 'mp4', '--write-info-json',
        '--concurrent-fragments', '2']
for u in urls:
    if sec:
        a, b = sec.split('-')
        tag = re.sub(r'[^0-9]', '', a) + '-' + re.sub(r'[^0-9]', '', b)
        cmd = base + ['--download-sections', f'*{a}-{b}', '--force-keyframes-at-cuts',
                      '-o', os.path.join(lib, 'sections', f'%(id)s_{tag}.%(ext)s'), u]
    else:
        cmd = base + ['--download-archive', arch, '-o', os.path.join(lib, '%(id)s_%(title).60B.%(ext)s'), u]
    subprocess.run(cmd)
