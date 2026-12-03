#!/usr/bin/env python3
"""Usage: search_quotes.py ROOT "keywords" [--part 7] [--stakes ordeal] [--top 20] [--full]
All keywords must appear (case-insensitive) in quote/question/characters/topics/title. Ranked by score."""
import argparse, csv, os, re, sys
ap = argparse.ArgumentParser()
ap.add_argument('root'); ap.add_argument('keywords', nargs='?', default='')
ap.add_argument('--part'); ap.add_argument('--stakes'); ap.add_argument('--top', type=int, default=20)
ap.add_argument('--char'); ap.add_argument('--full', action='store_true', help='print quote_full')
a = ap.parse_args()
rows = list(csv.DictReader(open(os.path.join(a.root, 'library/text/quotes.csv'), encoding='utf-8')))
kws = [k for k in re.split(r'\s+', a.keywords.strip()) if k]
part = ('Part ' + a.part) if a.part and a.part.isdigit() else a.part
def ok(r):
    hay = ' '.join(r[k] for k in ('quote_full', 'question', 'characters', 'topics', 'title')).lower()
    if any(k.lower() not in hay for k in kws): return False
    if part and part.lower() not in r['parts'].lower().split(';'): return False
    if a.stakes and a.stakes.lower() not in r['stakes'].split(';'): return False
    if a.char and a.char.lower() not in r['characters'].lower(): return False
    return True
hits = sorted((r for r in rows if ok(r)), key=lambda r: -float(r['score']))
print('%d hits' % len(hits))
for r in hits[:a.top]:
    t = r['quote_full'] if a.full else r['quote'][:160]
    print('%s · %s · %s · %s' % (r['quote_id'], r['score'], r['stakes'] or '-', t.replace('\n', ' ')))
