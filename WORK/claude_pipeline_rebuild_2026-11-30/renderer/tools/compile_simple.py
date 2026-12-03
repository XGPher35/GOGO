#!/usr/bin/env python3
"""Generic fresh-script compiler: brief.json + words.json -> plan.json (fermi-plan/1).

For new videos that are not KQ: no edit.json refs, no baked SFX. Each brief beat names its start
word; the beat runs to the next beat's start. Every layer decision (asset, crop/focus, entrance,
motion, exit, treatment) is in the brief, so the renderer consumes an explicit plan.

Usage: python compile_simple.py BRIEF.json   -> writes plan.json next to the brief
"""
import hashlib, json, math, subprocess, sys
from pathlib import Path

EXIT_OK = {'cut', 'fade', 'push', 'whip-pan', 'zoom-blur'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dims(p):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height:format=duration', '-of', 'json', str(p)],
                       capture_output=True, text=True).stdout
    j = json.loads(o)
    s = j['streams'][0]
    d = j.get('format', {}).get('duration')
    return s['width'], s['height'], float(d) if d and p.suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv') else None


def main():
    bp = Path(sys.argv[1])
    B = json.loads(bp.read_text())
    base = bp.parent
    pub = Path(B['publicDir'])
    fps = B.get('fps', 30)
    speed = B.get('speed', 1.0)
    words = json.loads((base / B['words']).read_text())
    moves_used = any('move' in b for b in B['beats'])
    if moves_used:   # move beats -> explicit layers/strips/accents (renderer/tools/moves.py); old briefs skip this
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import moves
        B = moves.expand(B, words)
        (base / 'brief.expanded.json').write_text(json.dumps(B, indent=1, ensure_ascii=False))
    fix = {k.lower(): v for k, v in B.get('captionFixes', {}).items()}
    end_s = words[-1]['e'] + B.get('tailSeconds', 0.3)
    src_frames = math.ceil(end_s * fps) + B['thumbnail'].get('frames', 2)
    output_thumbnail = B['thumbnail'].get('clock') == 'output'
    if output_thumbnail:
        # Reserve exactly N OUTPUT frames after the last spoken word, at any speed.
        output_frames = math.ceil(end_s * fps / speed - 1e-9) + B['thumbnail'].get('frames', 2)
        src_frames = math.floor(output_frames * speed + 1e-9)
    else:
        output_frames = math.ceil(src_frames / speed - 1e-9)
    F = lambda s: int(round(s * fps))
    beats_in = B['beats']
    starts = [F(words[b['startWord']]['s']) if i else 0 for i, b in enumerate(beats_in)]
    speech_end_frame = math.ceil(end_s * fps) if output_thumbnail else src_frames - B['thumbnail'].get('frames', 2)
    starts.append(speech_end_frame)
    beats, prev_ent = [], None
    for i, b in enumerate(beats_in):
        frm, to = starts[i], starts[i + 1]
        w0 = b['startWord']
        w1 = (beats_in[i + 1]['startWord'] - 1) if i + 1 < len(beats_in) else len(words) - 1
        nxt = beats_in[i + 1] if i + 1 < len(beats_in) else None
        layers = []
        for j, L in enumerate(b['layers']):
            src = L['src']
            w, h, dur = dims(pub / src)
            ent = L.get('entrance', {'type': 'cut', 'frames': 0})
            if prev_ent and ent['type'] == prev_ent and ent['type'] != 'cut' and j == 0:
                raise SystemExit(f"{b['id']}: entrance {ent['type']} repeats previous beat")
            ne = (nxt['layers'][0].get('entrance', {'type': 'cut'}) if nxt else {'type': 'cut'})
            ex_t = ne['type'] if ne['type'] in EXIT_OK else 'cut'
            m = L.get('motion', {})
            if abs(m.get('scaleTo', 1.08) - m.get('scaleFrom', 1.0)) < 0.08 and not m.get('panX') and not m.get('panY'):
                raise SystemExit(f"{b['id']}: motion below the 8% perceptible-zoom rule")
            layers.append({
                'id': f"{b['id']}.{L.get('track', 'base')}{j}", 'z': L.get('z', j + 1), 'track': L.get('track', 'base'),
                'from': frm + F(L.get('delay', 0)), 'to': to,
                'asset': {'id': Path(src).stem, 'src': src, 'kind': 'video' if dur else 'image', 'mediaW': w, 'mediaH': h,
                          'clipIn': L.get('clipIn', 0.0), 'rate': 1.0, 'durationS': dur,
                          'credit': L.get('credit', B['defaultCredit']), 'illustrative': True},
                'layout': {'fit': L.get('fit', 'cover'), 'heroWidthFrac': L.get('heroWidthFrac', 1.0),
                           'anchorX': L.get('anchorX', 0.5), 'anchorY': L.get('anchorY', 0.5), 'crop': L.get('crop'),
                           'rotate': L.get('rotate', 0), 'shadow': False},
                'entrance': {'type': ent['type'], 'frames': ent.get('frames', 6), 'direction': ent.get('direction'), 'sfxPeak': None},
                'motion': {'scaleFrom': m.get('scaleFrom', 1.0), 'scaleTo': m.get('scaleTo', 1.1), 'panX': m.get('panX', 0),
                           'panY': m.get('panY', 0), 'ease': m.get('ease', 'linear'), **({'easeSpan': m['easeSpan']} if 'easeSpan' in m else {}), **({'holdFrames': F(m['holdS'])} if 'holdS' in m else {})},
                'exit': {'type': ex_t, 'frames': ne.get('frames', 6) if ex_t != 'cut' else 0, 'start': to,
                         'direction': ne.get('direction')},
                'bg': [dict(t, **{'from': frm + F(t['fromS']), 'to': frm + F(t['toS'])}) for t in L.get('treatments', [])],
            })
            for t in layers[-1]['bg']:
                t.pop('fromS', None); t.pop('toS', None)
        prev_ent = b['layers'][0].get('entrance', {}).get('type')
        beats.append({'id': b['id'], 'role': b['role'], 'wordStart': w0, 'wordEnd': w1,
                      'text': ' '.join(x['word'] for x in words[w0:w1 + 1]), 'from': frm, 'to': to,
                      'hook': b.get('hook', False), 'layers': layers, 'why': b.get('why', ''),
                      **{k: b[k] for k in ('move', 'shot') if k in b}})
    cw = []
    hi = {x.lower() for x in B['captions'].get('highlight', [])}
    red = {x.lower() for x in B['captions'].get('red', [])}
    for i, x in enumerate(words):
        raw = x['word'].strip('.,?!…').lower()
        shown = x['word'] if B['captions'].get('keepPunctuation') else x['word'].strip('.,?!…')
        text = fix.get(raw, shown)
        case = B['captions'].get('case', 'upper')
        text = text.upper() if case == 'upper' else text.lower() if case == 'lower' else text
        intro = i <= B['captions'].get('introLastWord', -1)
        color = 'red' if raw in red and intro else ('yellow' if intro or raw in hi else 'white')
        color = B['captions'].get('colorWords', {}).get(str(i), color)  # {"word index": "#hex"} per-word colour (body style)
        to = F(words[i + 1]['s']) if i + 1 < len(words) else speech_end_frame
        cw.append({'i': i, 'text': text, 'from': F(x['s']), 'to': max(to, F(x['s']) + 2), 'style': 'intro' if intro else 'body',
                   'color': color, 'pop': raw in hi})
    W_ = lambda i: F(words[i]['s'])
    strips = [{'id': s['id'], 'kind': s['kind'], 'beatId': s['beatId'], 'from': W_(s['fromWord']), 'to': W_(s['toWord']),
               'heading': s.get('heading', ''), 'text': s['text'], 'credit': s['credit'], 'highlightWords': s.get('highlightWords', []),
               'x': s.get('x', 40), 'y': s.get('y', 1030), 'width': s.get('width', 1000), 'enterFrames': s.get('enterFrames', 6), 'exitFrames': s.get('exitFrames', 4),
               **{k: s[k] for k in ('rotate', 'fontSize') if k in s}} for s in B.get('strips', [])]
    accents = [{'id': f'acc{i:02d}', 'frame': W_(a['word']) + a.get('offsetFrames', 0), 'kind': a['kind'], 'frames': a.get('frames', 6),
                'intensity': a.get('intensity', 0.5), 'color': a.get('color', '#FFFFFF'), 'scaleBump': a.get('scaleBump', 0.04),
                'sfx': {'index': -1, 'name': '', 'peakFrame': W_(a['word']), 'peakSource': 'word onset (no SFX track)', 'event': a.get('event', '')}}
               for i, a in enumerate(B.get('accents', []))]
    th = B['thumbnail']
    plan = {'schemaVersion': 'fermi-plan/1', 'slug': B['slug'], 'styleFamily': B['styleFamily'], 'fps': fps,
            'width': 1080, 'height': 1920, 'sourceFrames': src_frames, 'speed': speed, 'outputFrames': output_frames,
            'publicDir': str(pub), 'audio': B['audio'],
            'wordTimings': {'src': str(base / B['words']), 'count': len(words), 'clock': 'seconds at 1.0x -> frames round(s*fps)'},
            'thumbnail': {**th, 'fromFrame': (output_frames if output_thumbnail else src_frames) - th.get('frames', 2),
                          'toFrame': output_frames if output_thumbnail else src_frames},
            'beats': beats, 'captions': dict(json.loads(Path(B['captions']['styleFrom']).read_text())['captions'], words=cw,
                                               source=str(base / B['words'])),
            'strips': strips, 'accents': accents,
            'creditLines': [{'from': 0, 'to': src_frames, 'text': B['creditLine']}],
            'provenance': {'compiler': 'compile_simple.py', 'recipe': B['styleFamily'], 'brief': str(bp),
                           'inputs': [{'path': str(p), 'sha256': sha(p)} for p in
                                      [bp, base / B['words'], pub / B['audio']['src']] + sorted({pub / L['src'] for b in beats_in for L in b['layers']})
                                      + ([moves.LIB] if moves_used else [])]},
            'checks': {'entrances': [b['layers'][0]['entrance']['type'] for b in beats]}}
    if 'variants' in B:   # A/B tags (hook order, GIF count...) for the retention join
        plan['variants'] = B['variants']
    ov = B['captions'].get('styleOverride')
    if ov:
        def merge(a, b):
            for k, v in b.items():
                a[k] = merge(dict(a.get(k, {})), v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
            return a
        plan['captions']['style'] = merge(dict(plan['captions']['style']), ov)
    if 'fonts' in B['captions']:
        plan['captions']['fonts'] = B['captions']['fonts']
    if 'pop' in B['captions']:
        plan['captions']['pop'] = B['captions']['pop']
    plan['captions'].pop('words', None)
    plan['captions']['words'] = cw
    out = base / 'plan.json'
    out.write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    print(f'wrote {out} beats={len(beats)} frames={src_frames} sha256={sha(out)}')


if __name__ == '__main__':
    main()
