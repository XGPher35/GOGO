#!/usr/bin/env python3
"""What works: rank every own upload against its own period, then group by tag.

Score = d7 views (d3 if no d7 yet) ÷ median of the 10 nearest uploads by upload number (DF Daily method:
compare within period, never raw views). Noise floor: the same script varies 1.3–1.6×, so treat
groups with n<5 or differences <1.5× as hints, not findings.

Inputs (read only): catalog/uploads.csv (yt_stats.py), catalog/upload_tags.csv, and optional
analytics/tags_extra.csv (upload_no + any extra tag columns, e.g. theme, opener, controversy, editor,
length_band). Output: analytics/what_works.md.  Run: python what_works.py
"""
import collections, csv, statistics as st
from pathlib import Path

ROOT = Path('/mnt/d/$JJFAD')
W = Path(__file__).resolve().parents[1]
OUT = W / 'analytics' / 'what_works.md'


def load(p, key='upload_no'):
    return {r[key]: r for r in csv.DictReader(open(p, encoding='utf-8'))} if p.exists() else {}


def main():
    U = load(ROOT / 'catalog/uploads.csv')
    T = load(ROOT / 'catalog/upload_tags.csv')
    X = load(W / 'analytics' / 'tags_extra.csv')
    rows = sorted((int(n), float(u['d7_views'] or u['d3_views']), u, {**T.get(n, {}), **X.get(n, {})})
                  for n, u in U.items() if n.isdigit() and (u['d7_views'] or u['d3_views']))
    scored = []
    for i, (n, v, u, t) in enumerate(rows):
        nb = [x[1] for x in rows[max(0, i - 5):i] + rows[i + 1:i + 6]]
        scored.append((n, v / st.median(nb), u, t))
    dims = {'topic_type': lambda u, t: t.get('topic_type'), 'subject': lambda u, t: t.get('subject'),
            'opening_type': lambda u, t: u.get('opening_type'), 'hook_mode': lambda u, t: u.get('hook_mode')}
    for col in sorted({c for _, _, _, t in scored for c in t} - {'upload_no', 'topic_type', 'subject', 'part', 'basis', 'tagged_by'}):
        dims[col] = (lambda c: lambda u, t: t.get(c))(col)
    L = ['# What works (own channel)', '',
         f'{len(scored)} uploads with views, data through {max(u["data_through"] for _, _, u, _ in scored)}. '
         'Score = views ÷ median of the 10 nearest uploads. 1.0 = normal for its period. n<5 or <1.5× apart = hint only.', '']
    for name, get in dims.items():
        g = collections.defaultdict(list)
        for n, r, u, t in scored:
            g[get(u, t) or '(untagged)'].append((r, n))
        L += [f'## {name}', '| value | median score | n | ≥2× | best upload |', '|---|---:|---:|---:|---:|']
        for k, l in sorted(g.items(), key=lambda kv: -st.median([x[0] for x in kv[1]])):
            L.append(f'| {k} | {st.median([x[0] for x in l]):.2f}× | {len(l)} | {sum(x[0] >= 2 for x in l)} | #{max(l)[1]} |')
        L.append('')
    L += ['## Top 10', '| # | score | title |', '|---:|---:|---|']
    L += [f'| {n} | {r:.1f}× | {u["title"][:60]} |' for n, r, u, _ in sorted(scored, key=lambda x: -x[1])[:10]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
