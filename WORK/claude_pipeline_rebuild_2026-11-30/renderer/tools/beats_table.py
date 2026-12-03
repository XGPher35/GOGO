#!/usr/bin/env python3
"""Write a markdown beat/layer table for a plan (output-clock times).
Usage: python tools/beats_table.py <plan.json> <out.md> [--until-output-frame N]"""
import json, sys
from pathlib import Path

plan = json.loads(Path(sys.argv[1]).read_text())
out = Path(sys.argv[2])
until = int(sys.argv[sys.argv.index('--until-output-frame') + 1]) if '--until-output-frame' in sys.argv else plan['outputFrames'] - 1
sp, fps = plan['speed'], plan['fps']
T = lambda f: f / sp / fps  # source frame -> output seconds
src_limit = (until + 1) * sp
rows = []
for b in plan['beats']:
    if b['from'] >= src_limit:
        continue
    acc = [a for a in plan['accents'] if b['from'] <= a['frame'] < b['to']]
    acc_s = ', '.join(f"{T(a['frame']):.2f}s {a['kind']} ({a['sfx']['name'].split('_')[0]} pk src {a['frame']})" for a in acc) or '-'
    for k, L in enumerate(b['layers']):
        e, x, m = L['entrance'], L['exit'], L['motion']
        ent = e['type'] + (f" {e['direction']}" if e['direction'] else '') + f" {e['frames']}f" + (f" [sfx pk src {e['sfxPeak']}]" if e['sfxPeak'] is not None else '')
        ex = x['type'] + (f" {x['direction']}" if x['direction'] else '') + (f" @{T(x['start']):.2f}s" if x['type'] != 'cut' else f" @{T(L['to']):.2f}s")
        bg = '; '.join(f"blur{t['blur']}/dim{t['dim']} {T(t['from']):.2f}-{T(t['to']):.2f}s" for t in L['bg']) or '-'
        rows.append('| ' + ' | '.join([
            b['id'] if k == 0 else '', b['role'] if k == 0 else '', (b['text'] if k == 0 else ''),
            f"{T(L['from']):.2f}-{T(L['to']):.2f}s (src {L['from']}-{L['to']})",
            f"{L['track']}: {L['asset']['src']} ({L['layout']['fit']}{' w%.2f' % L['layout']['heroWidthFrac'] if L['layout']['fit'] == 'hero' else ''})",
            ent, f"{m['scaleFrom']}→{m['scaleTo']} (+{(m['scaleTo']/m['scaleFrom']-1)*100:.0f}%)", ex, bg, acc_s if k == 0 else '']) + ' |')
strips = [s for s in plan['strips'] if s['from'] < src_limit]
lines = [f"# {plan['slug']} beats (output clock, speed {sp}x; output s = source frame / {sp} / {fps})", '',
         f"Window: output frames 0-{until} (source < {src_limit:.1f}). Plan: {sys.argv[1]}", '',
         '| beat | role | words | output time | layer: asset | entrance | zoom | exit | bg treatment | accents |',
         '|---|---|---|---|---|---|---|---|---|---|'] + rows + ['', '## Strips', '',
         '| id | kind | output time | heading / text | highlight |', '|---|---|---|---|---|'] + [
         f"| {s['id']} | {s['kind']} | {T(s['from']):.2f}-{T(s['to']):.2f}s | {s['heading']} / {s['text']} | {', '.join(s['highlightWords']) or '-'} |" for s in strips]
out.write_text('\n'.join(lines) + '\n')
print(f'wrote {out} ({len(rows)} layer rows)')
