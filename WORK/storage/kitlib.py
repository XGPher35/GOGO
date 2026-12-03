"""Shared helpers for the clipping kit: catalog lookups and safe ffmpeg calls."""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, subprocess

FFMPEG = ['nice', '-n', '19', 'ffmpeg', '-hide_banner', '-v', 'error', '-y']


def cat(root, *p):
    return fr_paths.at(root).cat(*p)


def load_assets(root):
    return {a['asset_id']: a for a in csv.DictReader(open(cat(root, 'assets.csv'), encoding='utf-8'))}


def master_path(root, aid):
    """Local path of an asset's master file, or a clear error if it is cold/missing."""
    a = load_assets(root).get(aid)
    if not a:
        raise SystemExit(f'unknown asset_id {aid!r} (see catalog/assets.csv)')
    p = os.path.join(root, a['path'])          # an absolute path (cold tier outside root) wins over root
    tier = a.get('tier', 'local')
    if not os.path.exists(p) or (tier != 'local' and not (tier == 'cold' and os.path.isabs(a['path']))):
        raise SystemExit(f'{aid} is not on local disk (tier={tier}): mount the cold-tier disk or pull it from Drive first')
    return p, a


def proxy_path(root, aid, height=480):
    return os.path.join(fr_paths.at(root).proxies, f'{aid}_{height}p.mp4')


def gpu_ok():
    try:
        return subprocess.run(['nvidia-smi', '-L'], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def parse_ts(s):
    """'14:35.2' / '1:02:03' / '875.2' -> seconds."""
    parts = [float(x) for x in str(s).split(':')]
    sec = 0.0
    for x in parts:
        sec = sec * 60 + x
    return sec
