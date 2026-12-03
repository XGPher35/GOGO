#!/usr/bin/env python3
"""Phase 0 safety snapshot: inventory every file under the project root (read-only).

usage: nice -n 19 python3 WORK/storage/inventory.py '/mnt/d/$JJFAD' [out.csv]
Writes <root>/catalog/inventory_<date>.csv by default. Never moves or changes files.

Columns: path, zone, kind, ext, size, mtime, phash (sha1 of size + first/last 1 MB),
unsafe_name, duration_s, width, height, fps, vcodec (video/audio via ffprobe).
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime, hashlib, json, os, re, subprocess, sys
from collections import Counter

SKIP_DIRS = {'node_modules', '.git', '__pycache__', '_trash'}
KINDS = {
    'video': {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.m4v'},
    'audio': {'.wav', '.mp3', '.m4a', '.aac', '.flac', '.ogg', '.opus'},
    'image': {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.avif', '.bmp', '.svg'},
    'doc': {'.md', '.txt', '.pdf', '.docx', '.csv', '.html', '.srt', '.json'},
    'code': {'.py', '.ps1', '.ts', '.tsx', '.js', '.sh'},
    'archive': {'.zip', '.7z', '.rar', '.tar', '.gz'},
    'binary': {'.exe', '.dll', '.onnx', '.bin', '.winmd'},
}
UNSAFE = re.compile(r'[^\x20-\x7E]|[$&;|()\[\]{}<>!`\'"*?]')


def kind_of(ext):
    for k, s in KINDS.items():
        if ext in s:
            return k
    return 'other'


def phash(path, size):
    m = hashlib.sha1(str(size).encode())
    with open(path, 'rb') as fh:
        m.update(fh.read(1 << 20))
        if size > 2 << 20:
            fh.seek(-(1 << 20), 2)
            m.update(fh.read(1 << 20))
    return m.hexdigest()[:16]


def probe(path):
    try:
        o = subprocess.run(['nice', '-n', '19', 'ffprobe', '-v', 'error', '-show_entries',
                            'format=duration:stream=codec_type,codec_name,width,height,r_frame_rate',
                            '-of', 'json', path], capture_output=True, text=True, timeout=30).stdout
        j = json.loads(o or '{}')
    except Exception:
        return {}
    v = next((s for s in j.get('streams', []) if s.get('codec_type') == 'video'), {})
    fps = ''
    if v.get('r_frame_rate', '0/0') not in ('0/0', ''):
        n, d = v['r_frame_rate'].split('/')
        fps = round(float(n) / float(d), 3) if float(d) else ''
    return {'duration_s': round(float(j.get('format', {}).get('duration', 0) or 0), 2),
            'width': v.get('width', ''), 'height': v.get('height', ''), 'fps': fps,
            'vcodec': v.get('codec_name', '')}


def zone_of(rel):
    parts = rel.split(os.sep)
    if len(parts) == 1:
        return 'root_loose'
    if parts[0] == 'WORK' and len(parts) > 2:
        return 'WORK/' + parts[1]
    return parts[0]


def main():
    root = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        fr_paths.at(root).catalog, f'inventory_{datetime.date.today().isoformat()}.csv')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    rows = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not (d == root and x == 'catalog'))
        for f in sorted(files):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root)
            try:
                st = os.stat(p)
            except OSError:
                continue
            ext = os.path.splitext(f)[1].lower()
            k = kind_of(ext)
            r = {'path': rel, 'zone': zone_of(rel), 'kind': k, 'ext': ext, 'size': st.st_size,
                 'mtime': datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
                 'phash': '', 'unsafe_name': int(bool(UNSAFE.search(f)))}
            try:
                r['phash'] = phash(p, st.st_size)
            except OSError:
                pass
            if k in ('video', 'audio'):
                r.update(probe(p))
            rows.append(r)
    cols = ['path', 'zone', 'kind', 'ext', 'size', 'mtime', 'phash', 'unsafe_name',
            'duration_s', 'width', 'height', 'fps', 'vcodec']
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    tot = sum(r['size'] for r in rows)
    print(f'{len(rows)} files, {tot / 1e9:.2f} GB -> {out}')
    zb = Counter()
    for r in rows:
        zb[r['zone']] += r['size']
    print('by zone:', ', '.join(f'{z} {b / 1e9:.2f}GB' for z, b in zb.most_common(10)))
    kb = Counter()
    for r in rows:
        kb[r['kind']] += r['size']
    print('by kind:', ', '.join(f'{k} {b / 1e9:.2f}GB' for k, b in kb.most_common()))
    print('unsafe names:', sum(r['unsafe_name'] for r in rows))


if __name__ == '__main__':
    main()
