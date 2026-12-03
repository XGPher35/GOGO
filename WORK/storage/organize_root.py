#!/usr/bin/env python3
"""Phase 2: sort the loose files in the project root into library/ with shell-safe names.

usage:
  python3 WORK/storage/organize_root.py '/mnt/d/$JJFAD'            # dry run: writes catalog/phase2_plan.csv
  python3 WORK/storage/organize_root.py '/mnt/d/$JJFAD' --apply    # moves files (skips HOLD/REVIEW rows)
  python3 WORK/storage/organize_root.py '/mnt/d/$JJFAD' --restore  # moves everything in catalog/moves.csv (phase2) back

Moves only (never deletes). Every applied move is appended to catalog/moves.csv (phase, old, new, size, moved_at),
which is also what --restore uses, e.g. to reopen an old CapCut draft that links the old paths.
Reads catalog/inventory_*.csv (newest) for sizes, durations and resolutions.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime, glob, os, re, shutil, sys, unicodedata
from collections import Counter, defaultdict

ROOT = sys.argv[1]
MODE = 'apply' if '--apply' in sys.argv else 'restore' if '--restore' in sys.argv else 'dry'
CAT = fr_paths.at(ROOT).catalog
PLAN = os.path.join(CAT, 'phase2_plan.csv')
MOVES = os.path.join(CAT, 'moves.csv')
HOLD_SINCE = '2026-11-17'   # files added since the #44 (jojo45) prep stay put until that re-cut is exported
TEXT_EXT = {'.md', '.txt', '.py', '.json', '.csv', '.ts', '.tsx', '.ps1', '.html', '.srt'}


def slug(s, n=60):
    s = unicodedata.normalize('NFKC', s)
    s = s.encode('ascii', 'ignore').decode()
    s = re.sub(r'[^A-Za-z0-9]+', '-', s).strip('-').lower()
    return (s[:n].rstrip('-')) or 'untitled'


def classify(r):
    """Return (dest_dir, new_name, action, reason)."""
    p, kind, ext = r['path'], r['kind'], r['ext']
    stem = os.path.splitext(p)[0]
    # --- video
    if kind == 'video':
        ytid = re.search(r'\[([A-Za-z0-9_-]{11})\]', p)
        full_ep = not ytid and float(r['duration_s'] or 0) >= 1200
        m = full_ep and (re.search(r'Steel_Ball_Run.*?_-_(\d+)_(\d+p)', p) or re.search(r'Steel Ball Run.*?(?:- |Episode )(\d+)', p))
        if m:
            ep = int(m.group(1)); res = (m.group(2) if m.lastindex > 1 else f"{r['height']}p")
            src = '_animepahe' if 'animepahe' in p.lower() else ''
            return 'library/sources/anime/sbr', f'SBR_E{ep:02d}_{res}{src}.mp4', 'MOVE', 'SBR episode'
        m = re.search(r'Adventure_-_(\d+)_DVD_(\d+p)', p)
        if m:
            return 'library/sources/anime/ova1993', f'OVA_E{int(m.group(1)):02d}_{m.group(2)}_animepahe.mp4', 'MOVE', '1993 OVA episode'
        m = re.search(r'\[([A-Za-z0-9_-]{11})\]', p)
        if m:
            title = stem.replace(f'[{m.group(1)}]', '')
            return 'library/sources/youtube', f'{m.group(1)}_{slug(title)}{ext}', 'MOVE', 'YouTube download (ID in name)'
        if r['height'] and r['width'] and int(r['height']) > int(r['width']):
            return 'library/sources/other', f'{slug(stem)}{ext}', 'REVIEW', 'vertical video: maybe an old Fermi export or a reference Short?'
        return 'library/sources/other', f'{slug(stem)}{ext}', 'MOVE', 'other video (no source ID)'
    # --- audio
    if kind == 'audio':
        m = re.match(r'(?i)jojo?(\d+)(.*)', stem)
        if m:
            tail = slug(m.group(2)) if slug(m.group(2)) != 'untitled' else ''
            return 'library/audio/vo', f'joj{int(m.group(1)):02d}{("_" + tail) if tail else ""}{ext}', 'MOVE', 'voice-over take'
        m = re.match(r'Generated Audio (\w+) (\d+), (\d{4}) - (\d+)_(\d+)(AM|PM)', stem)
        if m:
            d = datetime.datetime.strptime(f'{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}:{m.group(5)} {m.group(6)}', '%B %d %Y %I:%M %p')
            return 'library/audio/vo/_tts_unsorted', f'tts_{d:%Y-%m-%d_%H%M}{ext}', 'MOVE', 'AI Studio TTS output, not matched to a Short'
        if ' - ' in stem and ext == '.mp3':
            return 'library/audio/music', f'{slug(stem)}{ext}', 'MOVE', 'music track (Title - Artist)'
        if ext == '.mp3':
            return 'library/audio/sfx', f'{slug(stem)}{ext}', 'MOVE', 'sound effect'
        return 'library/audio/_unsorted', f'{slug(stem)}{ext}', 'REVIEW', 'unknown audio'
    # --- images
    if kind == 'image' or 'type=jpg' in p:
        m = re.match(r'Screenshot (\d{4}-\d{2}-\d{2}) (\d{6})', stem)
        if m:
            return 'library/sources/images/screenshots', f'screenshot_{m.group(1)}_{m.group(2)}{ext}', 'MOVE', 'screenshot'
        e = ext if kind == 'image' else '.jpg'
        return 'library/sources/images/_unsorted', f'{slug(stem)}{e}', 'MOVE', 'image, to be tagged in Phase 3'
    # --- the rest
    if ext == '.md':
        return 'WORK/notes', f'{slug(stem)}{ext}', 'MOVE', 'note belongs in WORK'
    if ext == '.pdf':
        return 'library/text/_unsorted', f'{slug(stem)}{ext}', 'MOVE', 'PDF document'
    if ext == '.zip':
        return '_trash/review', os.path.basename(p), 'REVIEW', 'archive: probably an old copy of WORK/remotion_johnny_gyro'
    return 'library/_unsorted', f'{slug(stem)}{ext}', 'REVIEW', 'unknown file type'


def load_texts():
    """All text files in WORK (minus deps/venvs/catalog) for the reference check."""
    texts = {}
    for d, dirs, files in os.walk(os.path.join(ROOT, 'WORK')):
        dirs[:] = [x for x in dirs if x not in ('node_modules', '.venv', '.deps', '__pycache__', '.git')]
        for f in files:
            if os.path.splitext(f)[1].lower() in TEXT_EXT and 'storage_dupes' not in f:
                p = os.path.join(d, f)
                try:
                    if os.path.getsize(p) < 20e6:
                        texts[os.path.relpath(p, ROOT)] = open(p, encoding='utf-8', errors='ignore').read()
                except OSError:
                    pass
    return texts


def dry_run():
    inv = sorted(glob.glob(os.path.join(CAT, 'inventory_*.csv')))[-1]
    rows = [r for r in csv.DictReader(open(inv, encoding='utf-8')) if r['zone'] == 'root_loose']
    texts = load_texts()
    by_phash = defaultdict(list)
    for r in rows:
        by_phash[r['phash']].append(r['path'])
    plan, taken = [], Counter()
    for r in sorted(rows, key=lambda r: r['path']):
        if not os.path.exists(os.path.join(ROOT, r['path'])):
            continue
        dest, name, action, reason = classify(r)
        base, ext = os.path.splitext(name)
        key = f'{dest}/{name}'.lower()
        taken[key] += 1
        if taken[key] > 1:
            name = f'{base}-{taken[key]}{ext}'
        bn = os.path.basename(r['path'])
        refs = [t for t, txt in texts.items() if bn in txt]
        if action == 'MOVE' and r['mtime'][:10] >= HOLD_SINCE:
            action, reason = 'HOLD', f'{reason}; added on/after {HOLD_SINCE}, may be in the jojo45 (#44) CapCut draft'
        elif action == 'MOVE' and any('araki_hike_ipod' in t for t in refs):
            action, reason = 'HOLD', f'{reason}; listed as a source of the #44 hike project (jojo45)'
        dupes = [x for x in by_phash[r['phash']] if x != r['path']] if r['phash'] else []
        if dupes and action == 'MOVE':
            action, reason = 'REVIEW', f'{reason}; byte-identical to {dupes[0]}'
        plan.append({'action': action, 'old': r['path'], 'new': f'{dest}/{name}', 'kind': r['kind'],
                     'size': r['size'], 'mtime': r['mtime'][:10], 'reason': reason,
                     'refs': len(refs), 'ref_files': ' | '.join(refs[:6])})
    with open(PLAN, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(plan[0]))
        w.writeheader(); w.writerows(plan)
    tot = Counter(); byte = Counter()
    for x in plan:
        tot[x['action']] += 1; byte[x['action']] += int(x['size'])
    print(f'DRY RUN: {len(plan)} root files -> {os.path.relpath(PLAN, ROOT)}')
    for a in ('MOVE', 'HOLD', 'REVIEW'):
        print(f'  {a:6s} {tot[a]:4d} files  {byte[a] / 1e9:.2f} GB')
    dests = Counter(x['new'].rsplit('/', 1)[0] for x in plan if x['action'] == 'MOVE')
    print('  MOVE destinations:', ', '.join(f'{d} ({n})' for d, n in dests.most_common()))
    print(f"  root files mentioned in WORK docs/code: {sum(1 for x in plan if x['refs'])}")


def apply():
    plan = list(csv.DictReader(open(PLAN, encoding='utf-8')))
    new = not os.path.exists(MOVES)
    n = 0
    with open(MOVES, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(['phase', 'old', 'new', 'size', 'moved_at'])
        for x in plan:
            if x['action'] != 'MOVE':
                continue
            src, dst = os.path.join(ROOT, x['old']), os.path.join(ROOT, x['new'])
            if not os.path.exists(src) or os.path.exists(dst):
                print('skip', x['old']); continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            w.writerow(['phase2', x['old'], x['new'], x['size'], datetime.datetime.now().isoformat(timespec='seconds')])
            n += 1
    print(f'moved {n} files; log: {os.path.relpath(MOVES, ROOT)}')


def restore():
    rows = [r for r in csv.DictReader(open(MOVES, encoding='utf-8')) if r['phase'] == 'phase2']
    n = 0
    for r in reversed(rows):
        src, dst = os.path.join(ROOT, r['new']), os.path.join(ROOT, r['old'])
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.move(src, dst); n += 1
    print(f'restored {n} files to their old paths (moves.csv kept)')


{'dry': dry_run, 'apply': apply, 'restore': restore}[MODE]()
