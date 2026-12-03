#!/usr/bin/env python3
"""Phase 4: catalog/projects.csv, one row per Short, tying together its upload number, YouTube ID,
CapCut draft, voice-over asset, finished export and working folder. Read-only; moves nothing.
usage: python3 WORK/storage/build_projects.py '/mnt/d/$JJFAD'
Working-folder links are a small hand-kept map (WORK_FOLDERS) because folder names don't follow the numbering.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, re, sys
ROOT = sys.argv[1]
CAT = fr_paths.at(ROOT).catalog
WORK_FOLDERS = {  # export slug -> working folder (relative to root)
    'johnnyandgyrofriends': 'WORK/remotion_johnny_gyro', 'diegojurassicpark': 'WORK/short_pilot/projects/scary_monsters',
    'wronghorsefarm': 'WORK/short_pilot/projects/wrong_horse_farm', 'johnnyandgyrolaugh': 'WORK/short_pilot/projects/opera',
    'ArakiBegs': 'WORK/short_pilot/projects/araki_photo_permission', 'willzeppeliweird': 'WORK/short_pilot/projects/zeppeli_design',
    'ArakiEgypt': 'WORK/short_pilot/projects/araki_egypt', 'horseriding': 'WORK/short_pilot/projects/araki_hike_ipod',
    'gyrovsdiego': 'WORK/short_pilot/projects/episode_09_motion', 'funnyvalpres': 'WORK/short_pilot/projects/valentine'}
assets = {a['asset_id']: a for a in csv.DictReader(open(os.path.join(CAT, 'assets.csv'), encoding='utf-8'))}
gogo = 'All vids/GOGO-20261119T193138Z-1-001/GOGO'
rows, used = [], set()
for r in csv.DictReader(open(os.path.join(ROOT, 'All vids', 'GOGO_name_number_map.csv'), encoding='utf-8-sig')):
    slug = re.sub(r'^\w+?_[A-Za-z0-9_-]{11}_|^XX_deleted_|\.mp4$', '', r['proposed_name'])
    num = re.search(r'(\d+)', r['capcut_project'] or '')
    vo = f"vo_joj{int(num.group(1)):02d}" if num else ''
    vo = vo if vo in assets else (f"vo_joj{int(num.group(1))}" if num and f"vo_joj{int(num.group(1))}" in assets else '')
    wf = WORK_FOLDERS.get(slug, ''); used.add(wf)
    rows.append({'upload_no': r['public_order'], 'video_id': r['video_id'], 'status': 'deleted' if r['video_id'] == 'deleted' else 'published',
                 'title': r['title'], 'slug': slug, 'capcut_draft': r['capcut_project'], 'vo_asset': vo,
                 'export': f"{gogo}/{r['proposed_name']}" if os.path.exists(os.path.join(ROOT, gogo, r['proposed_name'])) else '',
                 'work_folder': wf, 'note': r['note']})
_SP = os.path.join(fr_paths.at(ROOT).short_pilot, 'projects')
for d in sorted(os.listdir(_SP)):
    p = os.path.relpath(os.path.join(_SP, d), ROOT)
    if os.path.isdir(os.path.join(ROOT, p)) and p not in used:
        rows.append({'upload_no': '', 'video_id': '', 'status': 'pilot/unpublished', 'title': '', 'slug': d, 'capcut_draft': '',
                     'vo_asset': '', 'export': '', 'work_folder': p, 'note': 'working folder with no matching upload'})
with open(os.path.join(CAT, 'projects.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"projects.csv: {len(rows)} rows | with export {sum(1 for x in rows if x['export'])} | with VO asset {sum(1 for x in rows if x['vo_asset'])} | with work folder {sum(1 for x in rows if x['work_folder'])}")
print('unmatched work folders:', [x['slug'] for x in rows if x['status'].startswith('pilot')])
