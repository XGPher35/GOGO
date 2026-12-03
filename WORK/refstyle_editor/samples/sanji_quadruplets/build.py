#!/usr/bin/env python3
"""Builds samples/sanji_quadruplets/edit.json from the voice's word alignment and the beat sheet below.

Stand-in content: the first 21.4 s of a local One Piece production (no JoJo media is on this machine).
Every visual cue is pinned to a spoken word, so retiming the voice only needs a rerun.

    python3 samples/sanji_quadruplets/build.py [--alignment path] [--out path]
"""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ALIGN = ('/mnt/windows/coding/codex/one-piece-shorts-system/work/'
                 'dfdaily-sanji-quadruplets-20261202/voice/alignment.json')
END = 21.36  # end of "real." -- the sample stops on the first payoff line
DURATION = 21.9

EMPHASIS = {'three', 'identical', 'one?', 'names', 'literally', 'Japanese.', 'face', 'curly',
            'red,', 'blue', 'green', '2022', 'real.'}


def load_words(path):
    words = json.load(open(path))['words']
    # everything up to and including the word that ends at END ("real.")
    last = next(i for i, w in enumerate(words) if abs(w['end'] - END) < 0.02)
    return words[:last + 1]


class Cue:
    """Word-time lookup: cue('three') -> start of the first 'three'; cue('Sanji', 2) -> the 2nd one."""

    def __init__(self, words):
        self.words = words

    def __call__(self, text, nth=1, edge='start'):
        key = re.sub(r'[^\w]', '', text).lower()
        hits = [w for w in self.words if re.sub(r'[^\w]', '', w['text']).lower() == key]
        if len(hits) < nth:
            raise SystemExit(f'cue not found: {text!r} #{nth}')
        return round(hits[nth - 1][edge], 3)


def captions(words):
    return {'words': [{'text': w['text'], 'start': w['start'], 'end': w['end'],
                       **({'emph': True} if w['text'] in EMPHASIS else {})} for w in words]}


def img(name):
    return {'src': f'media/{name}', 'kind': 'image'}


def vid(name, clip_in=0.0, rate=1.0):
    return {'src': f'media/{name}', 'kind': 'video', 'clipIn': clip_in, 'rate': rate}


def shots(c):
    """E2 base layer: one picture at a time, every cut on a spoken word."""
    S = []

    def shot(start, end, media, **kw):
        S.append({'start': start, 'end': end, 'media': media, **kw})

    # Hook: adult Sanji, centred on his face (spotlight + arrow land on it in E6).
    shot(0.0, c('three'), vid('v0.mp4'), anchor=[0.5, 0.32], zoom=[1.08, 1.22])
    # "three identical brothers": throne-room clip behind the sibling card (E3).
    shot(c('three'), c('when'), vid('v18.mp4', 0.1), layout='band', zoom=[1.0, 1.08])
    # "when Oda only ever planned to give him one?": lonely young Sanji; Oda card rises over it (E3).
    shot(c('when'), c('Their'), img('f13.png'), anchor=[0.55, 0.4], zoom=[1.05, 1.25],
         grades=[{'type': 'gray', 'from': c('one')}])  # E4: snaps gray on "one?"
    # "Their names give it away": Ichiji in front of the numbered clone soldiers.
    shot(c('Their'), c('because'), vid('v6.mp4', 0.2), layout='band', zoom=[1.0, 1.1])
    # "because Ichiji, Niji, Sanji and Yonji": numbered kids running; name cards build a collage (E5).
    shot(c('because'), c('literally'), vid('v48.mp4', 0.0, 0.7), layout='band', zoom=[1.0, 1.12])
    # "literally count one, two, three, four": the line-up, then a tight push to each shirt number.
    shot(c('literally'), c('one', 2), img('f33.png'), anchor=[0.5, 0.55], zoom=[1.0, 1.06])
    shot(c('one', 2), c('two'), img('f33.png'), anchor=[0.06, 0.62], zoom=[1.45, 1.55])
    shot(c('two'), c('three', 2), img('f33.png'), anchor=[0.9, 0.62], zoom=[1.45, 1.55])
    shot(c('three', 2), c('four'), img('f33.png'), anchor=[0.55, 0.66], zoom=[1.45, 1.55])
    shot(c('four'), c('in'), img('f33.png'), anchor=[0.33, 0.62], zoom=[1.45, 1.55])
    shot(c('in'), c('Ichiji', 2), img('f33.png'), anchor=[0.5, 0.55], zoom=[1.12, 1.0])
    # "Ichiji, Niji and Yonji even share Sanji's face and curly eyebrows"
    shot(c('Ichiji', 2), c('Niji', 2), img('f37.png'), anchor=[0.74, 0.4], zoom=[1.05, 1.15])
    shot(c('Niji', 2), c('Yonji', 2), img('f37.png'), anchor=[0.16, 0.45], zoom=[1.1, 1.2])
    shot(c('Yonji', 2), c("Sanji's"), img('f40.png'), anchor=[0.5, 0.35], zoom=[1.05, 1.18])
    shot(c("Sanji's"), c('curly'), img('f43.png'), anchor=[0.92, 0.55], zoom=[1.05, 1.2],
         grades=[{'type': 'gray', 'to': c('face')}])  # E4: gray -> colour snap on "face"
    shot(c('curly'), c('just'), img('f46.png'), anchor=[0.45, 0.3], zoom=[1.1, 1.3])
    # "just with red, blue and green hair": one hair colour per word (tints in E4).
    shot(c('just'), c('red'), img('f33.png'), anchor=[0.5, 0.5], zoom=[1.0, 1.06])
    shot(c('red'), c('blue'), img('f37.png'), anchor=[0.8, 0.35], zoom=[1.15, 1.25],
         grades=[{'type': 'tint', 'color': '#ff2b2b'}])
    shot(c('blue'), c('green'), vid('v68.mp4', 0.3), anchor=[0.45, 0.4], zoom=[1.1, 1.2],
         grades=[{'type': 'tint', 'color': '#2f7dff'}])
    shot(c('green'), c('Oda', 2), img('f40.png'), anchor=[0.5, 0.3], zoom=[1.15, 1.25],
         grades=[{'type': 'tint', 'color': '#36e04a'}])
    # "Oda explained it in a 2022 talk with ... Gosho Aoyama, who could not believe those names were
    # real": blurred line-up behind the author cards, quote strip and stickers (E5, E3, E7, E8).
    shot(c('Oda', 2), c('real'), img('f29.png'), anchor=[0.5, 0.5], zoom=[1.1, 1.3], blur=10,
         grades=[{'type': 'dim', 'amount': 0.3}])
    # Payoff: the four brothers again, hit on "real".
    shot(c('real'), DURATION, vid('v18.mp4', 0.0), anchor=[0.5, 0.75], zoom=[1.2, 1.35])
    for a, b in zip(S, S[1:]):
        if not (a['start'] < a['end'] == b['start']):
            raise SystemExit(f"shots not contiguous: {a['start']}-{a['end']} then {b['start']}")
    return S


def overlays(c):
    """Overlays in z-order (later = on top). Each block names the element it demonstrates."""
    O = []
    # E6 hook: spotlight on Sanji's face from frame 0, red arrow lands on "Sanji".
    O.append({'type': 'spotlight', 'start': 0.0, 'end': c('three'), 'cx': 0.5, 'cy': 0.4,
              'rx': 0.46, 'ry': 0.5, 'darkness': 0.78})
    O.append({'type': 'arrow', 'start': c('Sanji'), 'end': c('three'), 'tx': 0.74, 'ty': 0.3,
              'angle': -35, 'length': 280})
    # E6 again on "curly eyebrows": spotlight + arrow on the curl.
    O.append({'type': 'spotlight', 'start': c('curly'), 'end': c('just'), 'cx': 0.5, 'cy': 0.16,
              'rx': 0.42, 'ry': 0.3, 'darkness': 0.7})
    O.append({'type': 'arrow', 'start': c('curly'), 'end': c('just'), 'tx': 0.62, 'ty': 0.27,
              'angle': 50, 'length': 300, 'curl': -0.5})
    # E3 card pop-and-grow: the sibling line-up pops over the dimmed throne room on "three".
    O.append({'type': 'card', 'start': c('three'), 'end': c('when'), 'media': img('f29.png'),
              'enter': 'pop', 'width': [0.74, 0.86], 'y': 0.47, 'dimBehind': 0.62, 'border': 6})
    # E3 card rise: Oda's photo rises from the bottom on "Oda" and grows until "one?".
    O.append({'type': 'card', 'start': c('Oda'), 'end': c('one'), 'media': img('oda.png'),
              'enter': 'rise', 'width': [0.46, 0.6], 'y': 0.45, 'dimBehind': 0.5})
    # E5 tilted collage: one name card per spoken name, alternating sides, over the running kids.
    names = [('Ichiji', 'f24.png', 0.29, 0.29, -8, [0.5, 0.45]), ('Niji', 'f25.png', 0.71, 0.31, 7, [0.5, 0.45]),
             ('Sanji', 'f26.png', 0.29, 0.70, 6, [0.56, 0.5]), ('Yonji', 'f28.png', 0.71, 0.71, -7, [0.45, 0.4])]
    for name, pic, x, y, ang, anc in names:
        nth = 2 if name == 'Sanji' else 1
        O.append({'type': 'tilt', 'start': c(name, nth), 'end': c('literally'), 'media': img(pic),
                  'x': x, 'y': y, 'width': 0.5, 'angle': ang, 'aspect': 1.0, 'anchor': anc, 'border': 8})
    # E5 tilted author cards: Oda slides in from the left, Aoyama from the right over him.
    O.append({'type': 'tilt', 'start': c('Oda', 2), 'end': c('who'), 'media': img('oda.png'),
              'x': 0.33, 'y': 0.45, 'width': 0.5, 'angle': -6, 'border': 8})
    O.append({'type': 'tilt', 'start': c('Detective'), 'end': c('who'), 'media': img('aoyama.jpg'),
              'x': 0.66, 'y': 0.62, 'width': 0.52, 'angle': 6, 'border': 8})
    # E3 card pop: Aoyama's photo on "who could not believe".
    O.append({'type': 'card', 'start': c('who'), 'end': c('real'), 'media': img('aoyama.jpg'),
              'enter': 'pop', 'width': [0.62, 0.72], 'y': 0.54, 'dimBehind': 0.4})
    # E8 stickers: "? ? ?" around Aoyama on "believe".
    O.append({'type': 'sticker', 'start': c('believe'), 'end': c('real'), 'glyph': '?',
              'items': [{'x': 0.27, 'y': 0.262, 'rot': -14}, {'x': 0.5, 'y': 0.25, 'rot': 3},
                        {'x': 0.73, 'y': 0.262, 'rot': 14}]})
    # E7 source strip: Aoyama's line from the 2022 talk, highlighted as the voice says he could not
    # believe it. Verbatim from the fan translation in the production brief.
    O.append({'type': 'quote', 'start': c('2022'), 'end': c('real'),
              'text': 'Aoyama: There was a pretty funny one. Sanji, Niji, Ichiji. \u201cFor real?\u201d',
              'highlight': 'Sanji, Niji, Ichiji. \u201cFor real?\u201d', 'highlightAt': c('not'),
              'label': 'Oda \u00d7 Aoyama, OVER 100 Miracle Talk (2022) \u00b7 fan translation', 'y': 0.045})
    return O


def hits(S, O, c):
    """E9: punches, glitches, shakes and flashes, each on a word. Attached to whichever shot is up."""
    def on(t, key):
        shot = next(s for s in S if s['start'] <= t < s['end'])
        shot.setdefault(key, []).append(t)

    for w in [c('one'), c('one', 2), c('two'), c('three', 2), c('four'), c('Japanese'), c('face'), c('real')]:
        on(w, 'punches')
    for w in [c('Their'), c('red'), c('blue'), c('green'), c('real')]:
        on(w, 'glitch')
    for w in [c('Japanese'), c('real')]:
        on(w, 'shake')
    O.append({'type': 'flash', 'at': c('Japanese'), 'frames': 3})
    O.append({'type': 'flash', 'at': c('real'), 'frames': 4})


# --- E10 sound -------------------------------------------------------------------------------------
SFX_DIR = os.path.join(HERE, '..', '..', 'public', 'audio', 'sfx')
_peaks = {}


def peak_offset(name):
    """Seconds from file start to its loudest sample (first second only), so the peak can sit on a frame."""
    if name not in _peaks:
        import array
        import wave
        with wave.open(os.path.join(SFX_DIR, name)) as w:
            if w.getsampwidth() != 2:
                raise SystemExit(f'{name}: expected 16-bit PCM')
            ch, rate = w.getnchannels(), w.getframerate()
            data = array.array('h', w.readframes(rate))
        i = max(range(len(data)), key=lambda k: abs(data[k]))
        _peaks[name] = (i // ch) / rate
    return _peaks[name]


def sound(edit):
    """One SFX per visual event, derived from the edit itself so retiming a cue moves its sound."""
    ev = []  # (time the hit should land, file, gain)

    def add(t, name, gain):
        ev.append((t, name, gain))

    add(0.0, 'deep-bass-thump-630030.wav', 0.6)
    tilt_whoosh = ['swipe-whoosh-60007.wav', 'short-swoosh-585257.wav']
    n_tilt = 0
    for o in edit['overlays']:
        k = o['type']
        if k == 'arrow':
            add(o['start'], 'pop-up-notification-242502.wav', 0.45)
        elif k == 'card' and o.get('enter', 'pop') == 'pop':
            add(o['start'] + 0.06, 'cork-pop-202230.wav', 0.7)
        elif k == 'card':
            add(o['start'] + 0.15, 'quick-air-whoosh-743010.wav', 0.7)
        elif k == 'tilt':
            add(o['start'] + 0.1, tilt_whoosh[n_tilt % 2], 0.55)
            n_tilt += 1
        elif k == 'quote':
            # No slide sound on the strip: "Paper Slide" removed by the creator, 2026-12-04 (its slow
            # build put it under Oda's card before the strip appeared).
            add(o['highlightAt'], 'idea-ding-407258.wav', 0.3)
        elif k == 'sticker':
            add(o['start'] + 0.05, 'cartoon-spring-boing-731262.wav', 0.4)
        elif k == 'flash':
            big = o['at'] == edit['shots'][-1]['start']
            add(o['at'], 'drama-boom-802074.wav' if big else 'hard-impact-hit-482267.wav', 0.75 if big else 0.55)
    for s in edit['shots']:
        for t in s.get('glitch', []):
            add(t, 'short-digital-glitch-458065.wav', 0.45)
    busy = [t for t, _, _ in ev]
    for s in edit['shots']:
        for t in s.get('punches', []):
            if all(abs(t - b) > 0.06 for b in busy):
                add(t, 'soft-impact-841274.wav', 0.5)

    sfx = []
    for t, name, gain in sorted(ev):
        at = round(t - peak_offset(name), 3)
        sfx.append({'src': f'audio/sfx/{name}', 'at': at, 'gain': gain})
    return {
        'voice': {'src': 'audio/voice.wav', 'gain': 1.0},
        'music': {'src': 'audio/music.wav', 'gain': 0.1, 'offset': 0.0, 'fadeOut': 0.5},
        'sfx': sfx,
    }


def build(words):
    c = Cue(words)
    S = shots(c)
    O = overlays(c)
    hits(S, O, c)
    edit = {
        'fps': 30, 'width': 1080, 'height': 1920, 'duration': DURATION,
        'font': 'fonts/LuckiestGuy-Regular.ttf',
        'shots': S,
        'overlays': O,
        'captions': captions(words),
    }
    edit['audio'] = sound(edit)
    return edit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--alignment', default=DEFAULT_ALIGN)
    ap.add_argument('--out', default=os.path.join(HERE, 'edit.json'))
    a = ap.parse_args()
    edit = build(load_words(a.alignment))
    with open(a.out, 'w') as f:
        json.dump(edit, f, indent=1)
    print(f"wrote {a.out}: {len(edit['shots'])} shots, {len(edit['overlays'])} overlays, "
          f"{len(edit['captions']['words'])} words")


if __name__ == '__main__':
    main()
