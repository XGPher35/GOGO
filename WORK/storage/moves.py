#!/usr/bin/env python3
"""Logged, reversible moves shared by every storage phase.

Every move is appended to <root>/catalog/moves.csv (phase, old, new, size, moved_at).
Undo a whole phase:  python3 WORK/storage/moves.py '/mnt/d/$JJFAD' --restore phase3
List phases:         python3 WORK/storage/moves.py '/mnt/d/$JJFAD' --list
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime, os, shutil, sys
from collections import Counter

FIELDS = ['phase', 'old', 'new', 'size', 'moved_at']


def _log(root):
    return fr_paths.at(root).file('moves_log')


def _size(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs)


def move(root, old, new, phase):
    """Move root/old -> root/new (file or folder), refusing to overwrite. Returns True if moved.
    Either side may be an absolute path outside root (cold tier): os.path.join keeps it, the log stores it as given."""
    src, dst = os.path.join(root, old), os.path.join(root, new)
    if not os.path.exists(src) or os.path.exists(dst):
        print(f'skip {old} -> {new} ({"missing" if not os.path.exists(src) else "target exists"})')
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    size = _size(src)
    shutil.move(src, dst)
    log = _log(root)
    new_file = not os.path.exists(log)
    with open(log, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new_file:
            w.writerow(FIELDS)
        w.writerow([phase, old, new, size, datetime.datetime.now().isoformat(timespec='seconds')])
    return True


def restore(root, phase):
    rows = [r for r in csv.DictReader(open(_log(root), encoding='utf-8')) if r['phase'] == phase]
    n = 0
    for r in reversed(rows):
        src, dst = os.path.join(root, r['new']), os.path.join(root, r['old'])
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            n += 1
    print(f'restored {n}/{len(rows)} moves of {phase} (log kept)')


if __name__ == '__main__':
    root = sys.argv[1]
    if '--restore' in sys.argv:
        restore(root, sys.argv[sys.argv.index('--restore') + 1])
    else:
        print(Counter(r['phase'] for r in csv.DictReader(open(_log(root), encoding='utf-8'))))
