#!/usr/bin/env python3
"""Moves expander: brief beats that say "move" -> the ordinary brief grammar (layers / strips / accents / sfxPlan).

Used by renderer/tools/compile_simple.py and tools/trim_and_mix.py (one expander, one mixer). Design: moves/DESIGN.md.

A move beat:
  {"id": "b06", "role": "BELIEF", "startWord": 40,
   "move": "body.cut" | ["body.whip-pan", "card.gif"],      base move first, then overlays (layers concatenated)
   "fill": {"clip": "video/x.mp4", "gif": "video/gif_y.mp4", "gifWord": 47},
   "tweak": {"layers": [{...}, null, {...}], "strips": [...], "accents": [...], "sfx": [...]},   deep-merged by index
   "shot": {"who": "Diavolo", "expression": "frightened", "cards": [{...}]}}               merged over the moves' spec

Rules
- "$slot" strings are replaced by fill[slot] (or the slot's default). A slot with no fill and no default is an error.
- Times/frames in move templates are tuned at library.tunedAtSpeed (1.1). At another brief speed every template time/frame
  value is multiplied by speed/tuned ONCE. Fill and tweak values are the brief author's own and are never scaled.
- Anchors: "beat" (beat start word), "nextBeat", "layer:N" (layer N of THIS move: its delayWord, else beat start + delay),
  or a word index from fill.
- Order: authored accents/strips first, then move-generated ones in beat order. sfxPlan (only when moves are present) is
  authored + move cues stable-sorted by time, atZero first.
- Cues may name a "category" instead of a "file"; tools/trim_and_mix.py resolves it (rotation in $W/sfx/<category>/).
"""
import copy, json, sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / 'moves' / 'library.json'
TIME_KEYS = {'holdS', 'delay', 'fromS', 'toS', 'plus', 'frames', 'offsetFrames', 'enterFrames', 'exitFrames'}


def load(path=LIB):
    L = json.loads(Path(path).read_text())
    return L, {m['id']: m for m in L['moves']}


def has_moves(brief):
    return any('move' in b for b in brief['beats'])


def _scale(x, k):
    """Scale literal time/frame values of a move template (strings like '$slot' are left alone)."""
    if isinstance(x, list):
        return [_scale(v, k) for v in x]
    if not isinstance(x, dict):
        return x
    out = {}
    for key, v in x.items():
        if key in TIME_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool):
            v = round(v * k) if isinstance(v, int) else round(v * k, 4)
        out[key] = _scale(v, k)
    return out


def _subst(x, fill, slots, where):
    if isinstance(x, str) and x.startswith('$'):
        name = x[1:]
        if name in fill:
            return fill[name]
        if 'default' in slots.get(name, {}):
            return slots[name]['default']
        raise SystemExit(f'{where}: slot "{name}" not filled (add it to the beat\'s "fill")')
    if isinstance(x, list):
        return [_subst(v, fill, slots, where) for v in x]
    if isinstance(x, dict):
        return {k: _subst(v, fill, slots, where) for k, v in x.items()}
    return x


def _merge(a, b):
    if b is None:
        return a
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def expand(brief, words, lib_path=LIB):
    """Return a NEW brief where every move beat has explicit layers etc. The input brief is not modified."""
    if not has_moves(brief):
        return brief
    L, M = load(lib_path)
    B = copy.deepcopy(brief)
    k = B.get('speed', 1.0) / L.get('tunedAtSpeed', 1.0)
    k = 1.0 if abs(k - 1) < 1e-9 else k
    beats = B['beats']
    sw = lambda i: words[i]['s']
    accents, strips, cues, counters = [], [], [], {}
    used_roles = set()

    def word_of(anchor, b, nxt, _layers=None):
        if isinstance(anchor, int):
            return anchor
        if anchor == 'beat':
            return b['startWord']
        if anchor == 'nextBeat':
            return nxt['startWord'] if nxt else len(words) - 1
        raise SystemExit(f"{b['id']}: unknown word anchor {anchor!r}")

    for i, b in enumerate(beats):
        role = b.get('role')
        first_of_role = role not in used_roles   # roleSfx goes on the role's FIRST beat, hand-written or not
        used_roles.add(role)
        if 'move' not in b:
            continue
        if 'layers' in b:
            raise SystemExit(f"{b['id']}: has both \"move\" and \"layers\"; use tweak, or drop the move")
        nxt = beats[i + 1] if i + 1 < len(beats) else None
        ids = [b['move']] if isinstance(b['move'], str) else list(b['move'])
        fill, tw = b.get('fill', {}), b.get('tweak', {})
        layers, b_strips, b_acc, b_sfx, specs = [], [], [], [], []
        for n, mid in enumerate(ids):
            if mid not in M:
                raise SystemExit(f"{b['id']}: unknown move {mid!r} (moves/library.json)")
            m = M[mid]
            if m.get('status') == 'reserved':
                raise SystemExit(f"{b['id']}: move {mid} is reserved ({m.get('reservedUntil', 'not ready')})")
            if n == 0 and m.get('kind') == 'overlay':
                raise SystemExit(f"{b['id']}: first move {mid} is an overlay; put a base move first")
            where = f"{b['id']}/{mid}"
            tpl = _scale({k_: m.get(k_, []) for k_ in ('layers', 'strips', 'accents', 'sfx')}, k)
            tpl = _subst(tpl, fill, m.get('slots', {}), where)
            first = len(layers)
            for Lr in tpl['layers']:
                if Lr.get('delayWord') is not None:
                    Lr['delay'] = round(sw(Lr['delayWord']) - sw(b['startWord']), 3)
                Lr.pop('delayWord', None)
                layers.append(Lr)
            for s in tpl['strips']:
                b_strips.append(s)
            for a in tpl['accents']:
                b_acc.append(a)
            for c in tpl['sfx']:
                at = c.pop('at', 'beat')
                if at.startswith('layer:'):
                    Lr = layers[first + int(at.split(':')[1])]
                    src_layer = m['layers'][int(at.split(':')[1])]
                    dw = fill.get(src_layer.get('delayWord', '')[1:]) if isinstance(src_layer.get('delayWord'), str) else None
                    c = {**c, 'word': dw} if dw is not None else {**c, 'beat': b['id'], **({'plus': Lr['delay']} if Lr.get('delay') else {})}
                elif at == 'beat':
                    c = {**c, 'beat': b['id']}
                else:
                    raise SystemExit(f'{where}: unknown sfx anchor {at!r}')
                b_sfx.append(c)
            if m.get('spec') is not None:
                specs.append(dict(m['spec'], move=mid, **({'kind': 'card'} if m.get('kind') == 'overlay' else {})))
            if m.get('hook') and 'hook' not in b:
                b['hook'] = True
        rs = L.get('roleSfx', {}).get(role)
        if rs and first_of_role:   # a hand-written first beat gets none: add the cue to its sfxPlan yourself
            b_sfx.append({**{k_: v for k_, v in rs.items() if k_ not in ('at', 'note')}, 'beat': b['id']})
        for key, lst in (('layers', layers), ('strips', b_strips), ('accents', b_acc), ('sfx', b_sfx)):
            for j, t in enumerate(tw.get(key, [])):
                if j >= len(lst):
                    raise SystemExit(f"{b['id']}: tweak.{key}[{j}] but the moves make only {len(lst)}")
                lst[j] = _merge(lst[j], t)
        b['layers'] = layers
        for s in b_strips:
            sid = s.pop('id', 's#')
            if '#' in sid:
                counters[sid] = counters.get(sid, 0) + 1
                sid = sid.replace('#', str(counters[sid]))
            frm, to = s.pop('from', 'beat'), s.pop('to', 'nextBeat')
            strips.append({'id': sid, 'beatId': b['id'], 'fromWord': word_of(frm, b, nxt, layers),
                           'toWord': word_of(to, b, nxt, layers), **s})
        for a in b_acc:
            at = a.pop('at', 'beat')
            accents.append({'word': word_of(at, b, nxt, layers), **a})
        cues += b_sfx
        # shot spec (QA check 1b): base move spec, then overlay cards, then the brief's own "shot"
        base = dict(next((s for s in specs if s.get('kind') != 'card'), {}))
        cards = [dict(c, move=base.get('move')) for c in base.pop('cards', [])] + [s for s in specs if s.get('kind') == 'card']
        own = b.get('shot', {})
        shot = _merge({k_: v for k_, v in base.items() if k_ != 'kind'}, {k_: v for k_, v in own.items() if k_ != 'cards'})
        for j, c in enumerate(own.get('cards', [])):
            if j < len(cards):
                cards[j] = _merge(cards[j], c)
        if cards:
            shot['cards'] = [{k_: v for k_, v in c.items() if k_ != 'kind'} for c in cards]
        if shot:
            b['shot'] = shot
            for what, sp in [('shot', shot)] + [(f'shot.cards[{j}]', c) for j, c in enumerate(shot.get('cards', []))]:
                miss = [f for f in ('who', 'expression') if sp.get('face') == 'required' and not sp.get(f)]
                if miss:
                    print(f"WARNING {b['id']} {what}: face required but no {'/'.join(miss)} (add \"shot\": {{\"who\": ..., \"expression\": ...}})", file=sys.stderr)

    B['accents'] = B.get('accents', []) + accents
    B['strips'] = B.get('strips', []) + strips

    def t_of(c):
        if c.get('atZero'):
            return -1.0
        base = sw(next(x for x in beats if x['id'] == c['beat'])['startWord']) if 'beat' in c else sw(c['word'])
        return base + c.get('plus', 0.0)
    B['sfxPlan'] = sorted(B.get('sfxPlan', []) + cues, key=t_of)
    B['_expandedBy'] = {'library': str(lib_path), 'version': L.get('version'), 'speedScale': k}
    return B


if __name__ == '__main__':   # debug: python moves.py BRIEF.json  -> prints the expanded brief
    import sys
    bp = Path(sys.argv[1])
    Bx = json.loads(bp.read_text())
    print(json.dumps(expand(Bx, json.loads((bp.parent / Bx['words']).read_text())), indent=1, ensure_ascii=False))
