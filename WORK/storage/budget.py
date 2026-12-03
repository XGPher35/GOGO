#!/usr/bin/env python3
"""Disk budget check: free space per disk and library size, with a stop-downloading warning.

usage: python3 WORK/storage/budget.py '/mnt/d/$JJFAD' [--min-free-gb 15]
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import glob, os, shutil, sys

root = sys.argv[1]
min_free = float(sys.argv[sys.argv.index('--min-free-gb') + 1]) if '--min-free-gb' in sys.argv else 15
COLD = fr_paths.at(root).cold          # Linux-side cold tier (TOSHIBA died Nov 20); cap below
COLD_CAP_GB = 60
mounts = [root, '/mnt/e', '/home', '/'] + [m for m in glob.glob('/media/*/*') if os.path.ismount(m)]
for m in mounts:
    if os.path.exists(m):
        u = shutil.disk_usage(m)
        print(f'{m:28s} free {u.free / 1e9:6.1f} GB of {u.total / 1e9:6.1f} GB')


def du(p):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs) if os.path.exists(p) else 0


cold_used = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(COLD) for f in fs) / 1e9 if os.path.exists(COLD) else 0
print(f'  cold tier {COLD}: {cold_used:.2f} GB used of {COLD_CAP_GB} GB cap' + ('  OVER CAP' if cold_used > COLD_CAP_GB else ''))
for sub in ('library/sources/anime', 'library/sources/youtube', 'library/proxies', 'library/audio', '_trash'):
    print(f'  {sub:28s} {du(os.path.join(root, sub)) / 1e9:6.2f} GB')
free = shutil.disk_usage(root).free / 1e9
print(('OK' if free >= min_free else 'STOP downloading full episodes') + f': {free:.1f} GB free on the project disk (limit {min_free:.0f} GB)')
