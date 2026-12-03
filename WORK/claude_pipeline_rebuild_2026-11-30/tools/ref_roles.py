#!/usr/bin/env python3
"""Reference analysis, join part: roles.json (role start words per video, labelled by one Haiku pass on the transcripts)
+ <vid>/shots.json + <vid>/words.json -> each shot gets the role of the word spoken at its midpoint; then a per-role summary.

Usage:  python tools/ref_roles.py review/refs/dfdaily          -> rewrites <vid>/shots.json (adds "role") + ROLE_SUMMARY.md
"""
import json, statistics as st, sys
from collections import Counter
from pathlib import Path

R = Path(sys.argv[1])
roles = json.loads((R / 'roles.json').read_text())
ORDER = ['H1', 'H2', 'H3', 'CONTEXT', 'BELIEF', 'ANSWER', 'TURN', 'PAYOFF', 'LOOP']
agg = {r: [] for r in ORDER}
timeline = {}
for vid in sorted(roles):
    S = json.loads((R / vid / 'shots.json').read_text())
    words = json.loads((R / vid / 'words.json').read_text())
    starts = sorted((x['startWord'], x['role']) for x in roles[vid])
    role_of = lambda k: [r for s, r in starts if s <= k][-1] if k >= starts[0][0] else starts[0][1]
    for sh in S['shots']:
        mid = (sh['from'] + sh['to']) / 2
        k = min(range(len(words)), key=lambda i: abs((words[i]['s'] + words[i]['e']) / 2 - mid))
        sh['role'] = role_of(k)
        agg.setdefault(sh['role'], []).append((vid, sh))
    (R / vid / 'shots.json').write_text(json.dumps(S, indent=1, ensure_ascii=False))
    timeline[vid] = [(r, round(words[s]['s'], 2)) for s, r in starts]

pct = lambda a, b: f'{100 * a / b:.0f}%' if b else '-'
med = lambda xs: round(st.median(xs), 1) if xs else None
L = ['# DF Daily references: per-role summary (deliverable 5)',
     'Inputs: census rows (type/layout/face, review/asset_audit/df_census) + tools/ref_analyze.py (60 fps cuts, white/grey/red/black runs, '
     'card boxes) + whisper words + roles.json (one Haiku pass on the transcripts, checked by Claude). One row = one census row (caption-split), '
     'so "shots" here are visual beats; durations use the cut-snapped boundaries.', '',
     '## When each role starts (seconds)', '', '| video | ' + ' | '.join(ORDER) + ' |', '|' + '---|' * (len(ORDER) + 1)]
for vid, tl in timeline.items():
    d = {}
    for r, t in tl: d.setdefault(r, t)
    L.append(f'| {vid} | ' + ' | '.join(str(d.get(r, '')) for r in ORDER) + ' |')
L += ['', '## Per role', '',
      '| role | beats | seconds | avg beat s | hard cuts in | CARD | face | types | white | grey | red<0.35s | black | card w% (median) | card cy% (median) | card grows (start->end w%) |',
      '|' + '---|' * 15]
for r in ORDER + [k for k in agg if k not in ORDER]:
    xs = [sh for _, sh in agg.get(r, [])]
    if not xs: continue
    secs = sum(s['dur'] for s in xs)
    ev = Counter(e['kind'] if e['kind'] != 'red' or e['to'] - e['from'] >= 0.35 else 'redshort' for s in xs for e in s['events'] if e['rel'] >= -0.25)
    cards = [s['card'] for s in xs if s['layout'] == 'CARD' and s['card'] and s['card'].get('mid')]
    grow = [c['end']['w%'] - c['start']['w%'] for c in cards if c.get('start') and c.get('end')]
    types = ', '.join(f'{k} {v}' for k, v in Counter(s['type'] for s in xs).most_common(3))
    L.append(f"| {r} | {len(xs)} | {secs:.1f} | {secs / len(xs):.2f} | {sum(1 for s in xs if s['cutIn'] == 'cut')} | "
             f"{pct(sum(s['dur'] for s in xs if s['layout'] == 'CARD'), secs)} | {pct(sum(s['dur'] for s in xs if s['face'] == 'yes'), secs)} | {types} | "
             f"{ev.get('white', 0)} | {ev.get('grey', 0)} | {ev.get('redshort', 0)} | {ev.get('black', 0)} | "
             f"{med([c['mid']['w%'] for c in cards])} | {med([c['mid']['cy%'] for c in cards])} | {med(grow)} |")
L += ['', '## Event list (white / grey / short red / black), with the role it falls in', '']
for vid in sorted(roles):
    S = json.loads((R / vid / 'shots.json').read_text())
    for e in S['events']:
        if e['kind'] == 'red' and e['to'] - e['from'] >= 0.35: continue
        sh = next((s for s in S['shots'] if s['from'] - 0.25 <= e['from'] < s['to']), None)
        L.append(f"- {vid} {e['from']:.2f}-{e['to']:.2f} {e['kind']} ({sh['role'] if sh else '?'}: {sh['what'][:50] if sh else ''})")
(R / 'ROLE_SUMMARY.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L[:40]))
