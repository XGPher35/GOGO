#!/usr/bin/env python3
"""Move original source videos from library/sources to cold storage, leaving symlinks.

Safe order per file: copy -> sha256 both sides -> only then replace the original with a symlink.
Hard-link groups are copied once and re-linked at the destination.
Writes a manifest CSV (path, bytes, sha256, cold path) and is idempotent (already-linked files are skipped).

Usage:
  python cold_move_sources.py --dry-run
  python cold_move_sources.py            # do it
  python cold_move_sources.py --restore  # copy every file back from cold and remove the symlink
"""
import argparse, csv, hashlib, os, shutil, sys, time
from pathlib import Path

ROOT = Path('/mnt/d/$JJFAD')
SRC = ROOT / 'library/sources'
COLD = Path('/mnt/e/JJFAD_cold')
VIDEO = {'.mp4', '.mkv', '.webm', '.mov', '.m4v', '.avi'}
HERE = Path(__file__).resolve().parent.parent
MANIFEST = HERE / 'storage/cold_move_manifest.csv'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(8 << 20), b''):
            h.update(b)
    return h.hexdigest()


def files():
    out = []
    for base, dirs, names in os.walk(SRC):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for n in names:
            p = Path(base) / n
            if p.suffix.lower() in VIDEO and not p.is_symlink() and p.is_file():
                out.append(p)
    return sorted(out)


def restore():
    rows = list(csv.DictReader(MANIFEST.open(encoding='utf-8')))
    for r in rows:
        p, c = Path(r['path']), Path(r['cold_path'])
        if p.is_symlink() and c.is_file():
            tmp = p.with_name('.restore_tmp_' + p.name)
            shutil.copy2(c, tmp)
            if sha(tmp) != r['sha256']:
                tmp.unlink(); print('HASH MISMATCH, left symlink:', p); continue
            os.replace(tmp, p)
            print('restored', p.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--restore', action='store_true')
    a = ap.parse_args()
    if a.restore:
        return restore()
    todo = files()
    by_inode = {}
    for p in todo:
        st = p.stat()
        by_inode.setdefault((st.st_dev, st.st_ino), []).append(p)
    need = sum(ps[0].stat().st_size for ps in by_inode.values())
    free = shutil.disk_usage(COLD.parent).free
    print(f'{len(todo)} files, {len(by_inode)} unique inodes, {need/1e9:.2f} GB to copy; cold free {free/1e9:.1f} GB')
    if need > free - 5e9:
        sys.exit('Not enough space on cold drive (keeping 5 GB margin)')
    if a.dry_run:
        for ps in by_inode.values():
            print('  ', ps[0].relative_to(ROOT), f'(+{len(ps)-1} hardlinks)' if len(ps) > 1 else '')
        return
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    new = not MANIFEST.exists()
    mf = MANIFEST.open('a', newline='', encoding='utf-8')
    w = csv.writer(mf)
    if new:
        w.writerow(['path', 'bytes', 'sha256', 'cold_path', 'moved_at'])
    t0 = time.time(); moved = 0
    for ps in by_inode.values():
        first = ps[0]
        size = first.stat().st_size
        h_src = sha(first)
        cold_first = COLD / first.relative_to(ROOT)
        cold_first.parent.mkdir(parents=True, exist_ok=True)
        if not (cold_first.exists() and cold_first.stat().st_size == size and sha(cold_first) == h_src):
            tmp = cold_first.with_name('.copy_tmp_' + cold_first.name)
            shutil.copy2(first, tmp)
            if sha(tmp) != h_src:
                tmp.unlink(); print('COPY HASH MISMATCH, skipped:', first); continue
            os.replace(tmp, cold_first)
        for p in ps:
            cold = COLD / p.relative_to(ROOT)
            if cold != cold_first and not cold.exists():
                cold.parent.mkdir(parents=True, exist_ok=True)
                os.link(cold_first, cold)
            # final check on the exact destination name, then swap the original for a symlink
            if cold.stat().st_size != size:
                print('SIZE MISMATCH, skipped:', p); continue
            link_tmp = p.with_name('.link_tmp_' + p.name)
            if link_tmp.exists() or link_tmp.is_symlink():
                link_tmp.unlink()
            os.symlink(cold, link_tmp)
            os.replace(link_tmp, p)
            w.writerow([str(p), size, h_src, str(cold), time.strftime('%Y-%m-%dT%H:%M:%S')]); mf.flush()
            moved += 1
        print(f'ok {size/1e6:7.0f} MB  {first.name[:80]}')
    mf.close()
    print(f'done: {moved} paths linked in {time.time()-t0:.0f}s; manifest {MANIFEST}')


if __name__ == '__main__':
    main()
