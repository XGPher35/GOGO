#!/usr/bin/env python3
"""Phase 1 quick wins: list (dry run) or move (--apply) safe-to-remove files into _trash/<date>/.

usage: python3 WORK/storage/trash_plan.py '/mnt/d/$JJFAD' [--apply] [--include-optional]
Never deletes. --apply moves each item to <root>/_trash/<date>/<original relative path> and appends
to _trash/<date>/MANIFEST.csv (path, bytes, sha256, reason). Duplicates are confirmed by a full
SHA-256 against the copy that is kept before anything moves. Empty the trash by hand after checking.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime, hashlib, os, shutil, sys

ROOT = sys.argv[1]
APPLY = '--apply' in sys.argv
OPTIONAL = '--include-optional' in sys.argv
DATE = datetime.date.today().isoformat()
TRASH = os.path.join(fr_paths.at(ROOT).trash, DATE)


def sha256(p):
    m = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 22), b''):
            m.update(b)
    return m.hexdigest()


def size_of(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs)


items = []  # (relpath, reason, verified)
R = lambda *a: os.path.join(ROOT, *a)

# R1: CapCut render backups that are byte-identical to an export in All vids/GOGO.
gogo = R('All vids', 'GOGO-20261119T193138Z-1-001', 'GOGO')
by_size = {}
for f in os.listdir(gogo):
    by_size.setdefault(os.path.getsize(os.path.join(gogo, f)), []).append(os.path.join(gogo, f))
bk = R('WORK', 'capcut_render_backup')
if os.path.isdir(bk):
    for f in sorted(os.listdir(bk)):
        p = os.path.join(bk, f)
        match = next((g for g in by_size.get(os.path.getsize(p), []) if sha256(g) == sha256(p)), None)
        if match:
            items.append((os.path.relpath(p, ROOT), f'identical to {os.path.relpath(match, ROOT)}', True))
        else:
            print(f'KEEP (no identical export found): {os.path.relpath(p, ROOT)}')

# R2: build temp from the GPT source-library handoff (outputs live in WORK/handoffs/FR_Source_Library_Handoff_2026-11-20).
if os.path.isdir(R('WORK', 'tmp')):
    items.append(('WORK/tmp', 'build temp for the Nov 20 source handoff; outputs kept in WORK/handoffs', True))

# R3: WORK-root copies of the source report/manifest, identical to the handoff folder copies.
for f in ('FR_Source_Library_Report_2026-11-20.md', 'FR_Source_Manifest_2026-11-20.csv'):
    a, b = R('WORK', f), R('WORK', 'handoffs', 'FR_Source_Library_Handoff_2026-11-20', f)
    if os.path.isfile(a) and os.path.isfile(b) and sha256(a) == sha256(b):
        items.append((os.path.relpath(a, ROOT), 'identical copy in WORK/handoffs/FR_Source_Library_Handoff_2026-11-20/', True))

# R4: Python bytecode caches (regenerated automatically).
for d, dirs, _ in os.walk(ROOT):
    # skip venvs (their caches belong to the environment) and folders already trashed whole
    dirs[:] = [x for x in dirs if x not in ('node_modules', '.git', '_trash', '.venv', 'venv', 'site-packages')
               and os.path.relpath(os.path.join(d, x), ROOT) != os.path.join('WORK', 'tmp')]
    for x in list(dirs):
        if x == '__pycache__':
            items.append((os.path.relpath(os.path.join(d, x), ROOT), 'Python cache, regenerated on next run', True))
            dirs.remove(x)

# Optional, only with --include-optional.
opt = [('WORK/remotion_johnny_gyro/node_modules', 'rebuild with `npm install` (needed again for the Remotion template)'),
       ('WORK/short_pilot/tools/ffmpeg-9.0.2-essentials_build', 'Windows ffmpeg build; Linux uses system ffmpeg (keep if editing on Windows)')]
opt_items = [(p, r, True) for p, r in opt if os.path.exists(R(p))]

rows = items + (opt_items if OPTIONAL else [])
total = 0
print(f"{'APPLY' if APPLY else 'DRY RUN'} -> {os.path.relpath(TRASH, ROOT)}/")
for rel, reason, _ in rows:
    s = size_of(R(rel)); total += s
    print(f'  {s / 1e6:8.1f} MB  {rel}\n              {reason}')
print(f'  total {total / 1e6:.1f} MB in {len(rows)} items')
if not OPTIONAL:
    for rel, reason, _ in opt_items:
        print(f'  (optional, not included) {size_of(R(rel)) / 1e6:.0f} MB  {rel}: {reason}')

if APPLY:
    os.makedirs(TRASH, exist_ok=True)
    man = os.path.join(TRASH, 'MANIFEST.csv')
    new = not os.path.exists(man)
    with open(man, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(['path', 'bytes', 'sha256', 'reason', 'moved_at'])
        for rel, reason, _ in rows:
            src, dst = R(rel), os.path.join(TRASH, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            digest = sha256(src) if os.path.isfile(src) else 'dir'
            shutil.move(src, dst)
            w.writerow([rel, size_of(dst), digest, reason, datetime.datetime.now().isoformat(timespec='seconds')])
    print(f'moved {len(rows)} items; manifest: {os.path.relpath(man, ROOT)}')
