#!/usr/bin/env python3
"""Intake: sort whatever landed in library/_inbox/ into the library, then proxy + shots + subtitle check + catalog row.

usage: python3 WORK/storage/intake.py '/mnt/d/$JJFAD' [--apply] [--series sbr --episode 7]   (default = dry run, prints the plan)
       python3 WORK/storage/intake.py '/mnt/d/$JJFAD' --restore [intake-<date>]            (undo: moves back, drops catalog rows + derived files)
Classes:
  full anime episode  video >= 20 min, no YouTube id; series/episode from the name or --series/--episode
                      -> COLD tier /home/arjit/jjfad_cold/anime/<series>/<SERIES>_E##_<h>p.<ext>  (60 GB cap; refused above it)
  YouTube download    [11-char id] in the name, a leading <id>_, or a .info.json sidecar -> library/sources/youtube/<id>_<slug>.<ext>
  image               -> library/sources/images/_unsorted/        audio -> library/audio/_unsorted/
  anything else / unclear episode / duplicate episode -> REVIEW (left in the inbox)
Every move is logged by moves.move() under phase intake-<date>. Cold paths are absolute in assets.csv (tier=cold).
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime, json, os, re, subprocess, sys, time
import moves
from inventory import phash, probe
from kitlib import cat

COLD_ROOT = fr_paths.at().cold
COLD_CAP = 60e9
EXT = {'video': {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.m4v'},
       'image': {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'},
       'audio': {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.opus', '.aac'}}
SERIES = [('sbr', r'steel.?ball.?run|\bsbr\b'), ('p5', r'golden.?wind|vento.?aureo'), ('p3', r'stardust.?crusaders'),
          ('p4', r'diamond.?is.?unbreakable'), ('p6', r'stone.?ocean'), ('p2', r'battle.?tendency'), ('p1', r'phantom.?blood')]
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def slug(s, n=70):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:n].strip('-')


def yt_id(name, sidecar):
    m = re.search(r'\[([A-Za-z0-9_-]{11})\]', name)
    if m:
        return m.group(1)
    if sidecar:
        try:
            i = json.load(open(sidecar, encoding='utf-8')).get('id', '')
            if re.fullmatch(r'[A-Za-z0-9_-]{11}', i):
                return i
        except Exception:
            pass
    m = re.match(r'([A-Za-z0-9_-]{11})_', name)            # our own <id>_<slug> naming; needs a mixed-looking id
    if m and re.search(r'[a-z]', m.group(1)) and re.search(r'[A-Z0-9]', m.group(1)):
        return m.group(1)
    return ''


def parse_episode(stem):
    """Return (series, episode|None, why). Episode is None unless exactly one number is plausible."""
    s = stem.replace('_', ' ')
    ser = next((k for k, p in SERIES if re.search(p, s, re.I)), '')
    t = re.sub(r'\b\d{3,4}[pi]\b|x26[45]|\bh\.?26[45]\b|\b(?:19|20)\d\d\b|\[[0-9A-Fa-f]{8}\]|\b10.?bit\b|\b5\.1\b|\bS\d{1,2}(?=E\d)', ' ', s, flags=re.I)
    t = re.sub(r'\b(?:part|pt|season|s)\s*\d+\b', ' ', t, flags=re.I)
    marked = {int(x) for x in re.findall(r'\b(?:episode|ep|e)\s*\.?\s*(\d{1,3})\b', t, re.I)}
    if len(marked) == 1:
        return ser, marked.pop(), ''
    if len(marked) > 1:
        return ser, None, 'several episode numbers'
    nums = {int(x) for x in re.findall(r'(?<![A-Za-z0-9.])(\d{1,3})(?![A-Za-z0-9])', t)}
    if len(nums) == 1:
        return ser, nums.pop(), ''
    return ser, None, 'no episode number' if not nums else 'several numbers'


def dir_size(p):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs) if os.path.isdir(p) else 0


def load_assets(root):
    f = cat(root, 'assets.csv')
    rd = csv.DictReader(open(f, encoding='utf-8'))
    return list(rd), rd.fieldnames


def save_assets(root, rows, cols):
    f = cat(root, 'assets.csv')
    with open(f + '.tmp', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
    os.replace(f + '.tmp', f)


def plan(root, flags):
    inbox = fr_paths.at(root).inbox
    files = []
    for d, ds, fs in os.walk(inbox):
        ds[:] = [x for x in ds if not x.startswith('.')]
        files += [os.path.join(d, f) for f in sorted(fs) if not f.startswith('.') and not f.endswith(('.part', '.ytdl', '.tmp'))]
    side = {f: f for f in files if f.endswith('.info.json')}
    assets, _ = load_assets(root)
    by_id = {a['asset_id']: a for a in assets}
    cold_used, items, taken = dir_size(COLD_ROOT), [], set()
    for f in files:
        if f in side:
            continue
        name, (stem, ext) = os.path.basename(f), os.path.splitext(os.path.basename(f))
        ext = ext.lower()
        kind = next((k for k, s in EXT.items() if ext in s), None)
        it = {'src': f, 'rel': os.path.relpath(f, root), 'name': name, 'kind': kind, 'size': os.path.getsize(f), 'cls': 'REVIEW', 'why': '', 'extra': []}
        items.append(it)
        if kind is None:
            it['why'] = 'unknown type'; continue
        if kind == 'image':
            it.update(cls='image', dest=f'library/sources/images/_unsorted/{name}', tier='local')
        elif kind == 'audio':
            it.update(cls='audio', dest=f'library/audio/_unsorted/{name}', tier='local')
        else:
            sc = os.path.join(os.path.dirname(f), stem + '.info.json')
            sc = sc if sc in side else ''
            it['probe'] = pr = probe(f)
            yid = yt_id(stem, sc)
            if yid:
                rest = re.sub(r'\[' + re.escape(yid) + r'\]', '', stem)
                rest = rest[len(yid) + 1:] if rest.startswith(yid + '_') else rest
                title = ''
                if sc and not slug(rest):
                    try: title = json.load(open(sc, encoding='utf-8')).get('title', '')
                    except Exception: pass
                nm = f'{yid}_{slug(rest) or slug(title) or "video"}'
                it.update(cls='youtube', dest=f'library/sources/youtube/{nm}{ext}', tier='local', yid=yid, aid='yt_' + yid)
                if sc:
                    it['extra'].append((sc, f'library/sources/youtube/{nm}.info.json'))
                old = by_id.get(it['aid'])
                if old and old['path'] != it['dest'] and os.path.exists(os.path.join(root, old['path'])):
                    n = 2
                    while f'{it["aid"]}~{n}' in by_id:
                        n += 1
                    it['aid'] += f'~{n}'; it['why'] = f'content already held as {old["asset_id"]}'
            elif (pr.get('duration_s') or 0) >= 1200:
                ser, ep, why = parse_episode(stem)
                ser = flags.get('series') or ser
                ep = int(flags['episode']) if flags.get('episode') else ep
                if not ser or ep is None:
                    it['why'] = why or 'series unknown'; continue
                h = pr.get('height') or 0
                nm = f'{ser.upper()}_E{ep:02d}_{h}p{ext}'
                dest = f'{COLD_ROOT}/anime/{ser}/{nm}'
                aid = f'{ser}_e{ep:02d}'
                if aid in by_id or dest in taken or os.path.exists(dest):
                    it['why'] = f'{aid} already catalogued/planned (needs a human)'; continue
                if cold_used + it['size'] > COLD_CAP:
                    it['why'] = f'WARNING cold tier would exceed {COLD_CAP / 1e9:.0f} GB ({(cold_used + it["size"]) / 1e9:.1f} GB); not moved'; continue
                cold_used += it['size']; taken.add(dest)
                it.update(cls='episode', dest=dest, tier='cold', aid=aid, series=ser)
            else:
                it['why'] = f'video {((pr.get("duration_s") or 0) / 60):.1f} min, no YouTube id'
    for it in items:                                              # never overwrite: target already on disk -> REVIEW
        if it['cls'] != 'REVIEW' and os.path.exists(os.path.join(root, it['dest'])):
            it.update(cls='REVIEW', why='target file already exists'); it.pop('dest')
    for f in side:                                                # orphan sidecars
        if not any(f == e[0] for it in items for e in it['extra']):
            items.append({'src': f, 'rel': os.path.relpath(f, root), 'name': os.path.basename(f), 'kind': None, 'size': 0,
                          'cls': 'REVIEW', 'why': 'sidecar without a video', 'extra': []})
    return items


def upsert(root, it, phase):
    a = {'asset_id': '', 'category': '', 'kind': it['kind'], 'series': it.get('series', ''), 'path': it['dest'] if it['tier'] == 'cold' else it['dest'],
         'tier': it['tier'], 'size': '', 'phash': '', 'duration_s': '', 'width': '', 'height': '', 'fps': '', 'vcodec': '',
         'watermark': '', 'youtube_id': it.get('yid', ''), 'source_url': '', 'added': datetime.date.today().isoformat(), 'notes': phase}
    p = it['dest'] if os.path.isabs(it['dest']) else os.path.join(root, it['dest'])
    a['size'] = os.path.getsize(p)
    a['phash'] = phash(p, a['size'])
    if it['kind'] in ('video', 'audio'):
        a.update({k: v for k, v in probe(p).items() if k in a})
    a['category'] = {'episode': 'anime_episode', 'youtube': 'youtube', 'image': 'image', 'audio': '_unsorted'}[it['cls']]
    a['asset_id'] = it.get('aid') or f'{a["category"]}_{a["phash"][:10]}'
    it['aid'] = a['asset_id']
    if it['cls'] == 'youtube':
        a['source_url'] = f'https://www.youtube.com/watch?v={it["yid"]}'
        a['series'] = ''
    if 'animepahe' in os.path.basename(p).lower():
        a['watermark'] = 'animepahe top-left'
    rows, cols = load_assets(root)
    rows = [r for r in rows if r['asset_id'] != a['asset_id']] + [{c: a.get(c, '') for c in cols}]
    save_assets(root, rows, cols)
    return a


def step(root, script, aid):
    t0 = time.time()
    r = subprocess.run(['nice', '-n', '19', PY, os.path.join(HERE, script), root, aid], capture_output=True, text=True)
    out = (r.stdout.strip().splitlines() or [''])[-1] if r.returncode == 0 else f'FAILED: {(r.stderr or r.stdout).strip()[-200:]}'
    print(f'    {script.split(".")[0]:6s} {time.time() - t0:5.0f}s  {out[:150]}')
    return out


def restore(root, phase):
    moves.restore(root, phase)
    rows, cols = load_assets(root)
    drop = [r for r in rows if r.get('notes', '').startswith(phase)]
    save_assets(root, [r for r in rows if r not in drop], cols)
    import shutil
    for r in drop:
        for f in (os.path.join(fr_paths.at(root).proxies, f'{r["asset_id"]}_480p.mp4'), cat(root, 'scenes', f'{r["asset_id"]}.csv')):
            if os.path.exists(f): os.remove(f)
        shutil.rmtree(cat(root, 'previews', r['asset_id']), ignore_errors=True)
    pl = cat(root, 'proxies.csv')
    if drop and os.path.exists(pl):
        ids = {r['asset_id'] for r in drop}
        keep = [l for l in open(pl, encoding='utf-8') if l.split(',')[0] not in ids]
        open(pl, 'w', encoding='utf-8').writelines(keep)
    print(f'dropped {len(drop)} catalog rows (+ proxies/shot lists) of {phase}')


def main():
    root = sys.argv[1]
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv[:-1] else None
    phase = 'intake-' + datetime.date.today().isoformat()
    if '--restore' in sys.argv:
        nxt = arg('--restore')
        return restore(root, nxt if nxt and not nxt.startswith('--') else phase)
    apply = '--apply' in sys.argv
    inbox = fr_paths.at(root).inbox
    if apply:
        os.makedirs(inbox, exist_ok=True)
    elif not os.path.isdir(inbox):
        print('library/_inbox/ does not exist yet (--apply creates it); nothing to do'); return
    items = plan(root, {'series': arg('--series'), 'episode': arg('--episode')})
    print(f'{"APPLY" if apply else "DRY RUN"} {phase}: {len(items)} file(s) in library/_inbox/')
    for it in items:
        dest = it.get('dest', '')
        print(f'  {it["cls"]:8s} {it["name"][:60]} ({it["size"] / 1e6:.1f} MB) -> {dest or "stays in inbox"}'
              + (f'  [{it["why"]}]' if it['why'] else '') + (f'  id={it["aid"]}' if it.get('aid') else ''))
    if not apply:
        return
    for it in [i for i in items if i['cls'] != 'REVIEW']:
        if not moves.move(root, it['rel'], it['dest'], phase):
            continue
        for sc, nd in it['extra']:
            moves.move(root, os.path.relpath(sc, root), nd, phase)
        a = upsert(root, it, phase)
        print(f'  moved {it["name"][:50]} -> {a["asset_id"]}')
        if it['kind'] == 'video':
            step(root, 'proxy.py', a['asset_id'])
            step(root, 'scenes.py', a['asset_id'])
            out = step(root, 'subs.py', a['asset_id'])
            m = re.search(r'subs yes (\d+) / unsure (\d+) / no (\d+)', out)
            if m:
                rows, cols = load_assets(root)
                for r in rows:
                    if r['asset_id'] == a['asset_id']:
                        r['notes'] = f'{phase}; subs yes {m.group(1)} unsure {m.group(2)} no {m.group(3)}'
                save_assets(root, rows, cols)


if __name__ == '__main__':
    main()
