#!/usr/bin/env python3
"""Search footage/footage_index.csv. Every word must match somewhere in the row (case-insensitive).
  footage_find.py valentine close-up            footage_find.py araki drawing --on-disk
  footage_find.py pucci --official              footage_find.py "made in heaven" --online
  footage_find.py valentine flag --manga         (searches manga/manga_index.csv: chapters + scenes)
Then: tools/dl_clip.sh --id <ID> for online rows."""
import csv, sys
from pathlib import Path
IDX = Path(__file__).resolve().parents[1] / ('manga/manga_index.csv' if '--manga' in sys.argv else 'footage/footage_index.csv')
args = [a for a in sys.argv[1:] if not a.startswith('--')]; flags = {a for a in sys.argv[1:] if a.startswith('--')}
if not args and not flags: print(__doc__); sys.exit(1)
rows = list(csv.DictReader(open(IDX, encoding='utf-8')))
rank = {'official': 0, 'fan-raw': 1, 'own-upload': 2, 'fan-edit': 3}
hits = []
for r in rows:
    text = ' '.join(r.values()).lower()
    if not all(a.lower() in text for a in args): continue
    if '--on-disk' in flags and r.get('status') != 'on_disk': continue
    if '--online' in flags and r.get('status') != 'online': continue
    if '--official' in flags and r.get('official') != 'official': continue
    hits.append(r)
hits.sort(key=lambda r: (rank.get(r.get('official', ''), 9), r.get('face') != 'yes', r.get('row_type') != 'shot'))
for r in hits[:40]:
    t = f"{r.get('shot_start','')}-{r.get('shot_end','')}" if r.get('shot_start') else ''
    if '--manga' in flags:
        print(f"{r['id']:6} P{r['part']} ch{r['chapter']:>4} p{r.get('page','') or '-':>3} {r['verification'][:13]:13} {r['scene'][:90]}\n{'':8} {r.get('image_url') or r['source_url']}"); continue
    print(f"{r['id']:8} {r.get('status',''):8} {r.get('official',''):10} {r.get('characters','')[:30]:30} "
          f"{r.get('framing',''):9} {r.get('expression',''):10} {t:13} {r.get('what_happens','')[:60]}")
    print(f"{'':8} {r.get('path') or r.get('url','')}")
print(f"{len(hits)} match(es){' (showing 40)' if len(hits) > 40 else ''}")
