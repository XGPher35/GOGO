#!/usr/bin/env python3
"""Phase 3: build catalog/assets.csv (one row per media file) from a fresh inventory.

usage: nice -n 19 python3 WORK/storage/build_catalog.py '/mnt/d/$JJFAD'
Read-only on media. Writes catalog/inventory_current.csv (fresh scan; the dated Phase 0 snapshot is kept),
catalog/assets.csv and catalog/content_dupe_candidates.csv (clips that may duplicate a full episode we hold).
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, re, subprocess, sys

ROOT = sys.argv[1]
CAT = fr_paths.at(ROOT).catalog
HERE = os.path.dirname(os.path.abspath(__file__))
INV = os.path.join(CAT, 'inventory_current.csv')
subprocess.run([sys.executable, os.path.join(HERE, 'inventory.py'), ROOT, INV], check=True)

rows = [r for r in csv.DictReader(open(INV, encoding='utf-8')) if r['kind'] in ('video', 'audio', 'image')]
SERIES = [('sbr', r'steel.?ball.?run|\bsbr\b|gyro|johnny|valentine|diego|pocoloco'),
          ('p1', r'phantom.?blood|jonathan|zeppeli|\bdio\b.*(1x|phantom)|dio.?brando'),
          ('p2', r'battle.?tendency|joseph|kars|esidisi|wamuu|caesar'),
          ('p3', r'stardust|jotaro|dio|polnareff|avdol|kakyoin|iggy|n.?doul|egypt'),
          ('p4', r'diamond|josuke|kira|yoshikage|rohan|morioh'),
          ('p5', r'golden.?wind|vento|giorno|bucciarati|diavolo|fugo|doppio|risotto|prosciutto|purple.?haze|torture.?dance'),
          ('p6', r'stone.?ocean|jolyne|pucci|emporio|made.?in.?heaven'),
          ('ova', r'ova1993|\bova\b')]


def series_of(path):
    s = path.lower()
    for k, pat in SERIES:
        if re.search(pat, s):
            return k
    return ''


def category(r):
    p = r['path'].replace('\\', '/')
    if p.startswith('library/sources/anime/'):
        return 'anime_episode'
    if p.startswith('library/sources/youtube/'):
        return 'youtube'
    if p.startswith('library/sources/other/'):
        return 'other_video'
    if p.startswith('library/sources/images/screenshots/'):
        return 'screenshot'
    if p.startswith('library/sources/images/'):
        return 'image'
    if p.startswith('library/audio/vo/_tts'):
        return 'tts'
    if p.startswith('library/audio/'):
        return p.split('/')[2]            # vo / music / sfx
    if p.startswith('All vids/'):
        return 'fermi_export'
    if r['zone'] == 'root_loose':
        return 'hold_root'
    if '/competitor_videos/' in p:
        return 'competitor'
    if '/remotion_' in p or '/short_pilot/' in p:
        return 'project_asset'
    if '/video_research/' in p:
        return 'research_sample'
    return 'other'


def asset_id(r, cat):
    name = os.path.basename(r['path'])
    m = re.match(r'([A-Za-z0-9_-]{11})_', name)
    if cat == 'youtube' and m:
        return 'yt_' + m.group(1)
    m = re.match(r'(SBR|OVA)_E(\d+)', name)
    if cat == 'anime_episode' and m:
        return f'{m.group(1).lower()}_e{m.group(2)}'
    m = re.match(r'(\d+|XX)_([A-Za-z0-9_-]{11}|deleted)_', name)
    if cat == 'fermi_export' and m:
        return f'fr{m.group(1).lower()}_{m.group(2)}'
    m = re.match(r'joj(\d+)(.*)\.', name)
    if cat == 'vo' and m:
        return f'vo_joj{m.group(1)}' + (re.sub(r'[^a-z0-9]+', '', m.group(2).lower()) and '_' + re.sub(r'[^a-z0-9]+', '', m.group(2).lower()))
    return f'{cat}_{r["phash"][:10]}'


assets, seen = [], {}
for r in rows:
    cat = category(r)
    aid = asset_id(r, cat)
    if aid in seen:                       # same content stored twice (e.g. a project copy): suffix, keep both rows
        seen[aid] += 1; aid = f'{aid}~{seen[aid]}'
    else:
        seen[aid] = 1
    name = os.path.basename(r['path'])
    yt = aid[3:] if aid.startswith('yt_') else ''
    assets.append({
        'asset_id': aid, 'category': cat, 'kind': r['kind'], 'series': series_of(r['path']),
        'path': r['path'], 'tier': 'local', 'size': r['size'], 'phash': r['phash'],
        'duration_s': r.get('duration_s', ''), 'width': r.get('width', ''), 'height': r.get('height', ''),
        'fps': r.get('fps', ''), 'vcodec': r.get('vcodec', ''),
        'watermark': 'animepahe top-left' if 'animepahe' in name.lower() else '',
        'youtube_id': yt, 'source_url': f'https://www.youtube.com/watch?v={yt}' if yt else '',
        'added': r['mtime'][:10], 'notes': ''})

# Keep rows whose file lives outside ROOT (cold tier, absolute path): inventory only scans ROOT.
OLD = os.path.join(CAT, 'assets.csv')
cols = list(assets[0])
kept = 0
if os.path.exists(OLD):
    have = {a['asset_id'] for a in assets}
    for o in csv.DictReader(open(OLD, encoding='utf-8')):
        if os.path.isabs(o['path']) and not os.path.abspath(o['path']).startswith(os.path.abspath(ROOT) + os.sep) and o['asset_id'] not in have:
            assets.append({c: o.get(c, '') for c in cols}); kept += 1
with open(os.path.join(CAT, 'assets.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(assets)

# Content-duplicate candidates: short clips whose title names an episode we hold in full.
eps = {a['asset_id']: a for a in assets if a['category'] == 'anime_episode'}
cands = []
for a in assets:
    if a['category'] != 'youtube':
        continue
    s = a['path'].lower()
    for eid, e in eps.items():
        ser, num = eid.split('_e')
        if ser == 'sbr' and re.search(r'steel.?ball.?run', s) and re.search(rf'episode.?{int(num)}\b', s):
            cands.append({'clip': a['asset_id'], 'clip_path': a['path'], 'episode': eid,
                          'clip_s': a['duration_s'], 'why': f'title names SBR episode {int(num)}, which is held in full'})
with open(os.path.join(CAT, 'content_dupe_candidates.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['clip', 'clip_path', 'episode', 'clip_s', 'why']); w.writeheader(); w.writerows(cands)

from collections import Counter
c = Counter(a['category'] for a in assets)
gb = Counter()
for a in assets:
    gb[a['category']] += int(a['size'])
print(f'assets.csv: {len(assets)} media assets ({kept} kept from outside root)')
print('  ' + ', '.join(f'{k} {c[k]} ({gb[k] / 1e9:.2f} GB)' for k, _ in gb.most_common()))
print(f'content-duplicate candidates: {len(cands)}')
for x in cands:
    print(f"  {x['clip']} ({x['clip_s']} s) may be inside {x['episode']}")
