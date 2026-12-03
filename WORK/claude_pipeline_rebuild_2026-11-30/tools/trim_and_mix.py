#!/usr/bin/env python3
"""Generic VO pause-trim + mix for plan-driven Shorts (replaces the per-video copies in plans/*/trim_and_mix.py).

Usage:  python tools/trim_and_mix.py plans/<slug>/brief.json

Reads from brief.json:
  vo              VO wav path (absolute, or relative to the rebuild folder)
  speed           voice speed-up (atempo on the VOICE ONLY; music/SFX stay natural)   default 1.1
  musicGain       Feel The Funk bed gain, starts at 1.95 s of the track              default 0.078
  closeFinalPause true = no gap before the final "So"
  pauseBefore     {"<word index>": seconds}: keep this much pause before that word instead of the 0.2 s cap
                  (e.g. a breath before the punchline / the closing question; ending test 2026-12-03, F15)
  endTail         seconds of silence after the last word (music keeps playing), source clock; default 0
                  (sets tailSeconds so the video lasts that long too)
  beats with "move" are expanded first by renderer/tools/moves.py (moves/library.json); the authored brief keeps
                  its move refs, the expansion is written to brief.expanded.json
  sfxPlan         list of cues ("file": an AUDIOS file, OR "category": pop|impact|glitch|riser|paper|rumble|shutter|rewind|whoosh,
                  which rotates through $W/sfx/<category>/*; empty/missing folder -> FALLBACK below, or the cue is skipped):
                    {"file": "awkward-moment.mp3", "atZero": true, "gain": 0.75}       intro, always alone at 0
                    {"file": "bamboo-hit-sound-effect.mp3", "beat": "b01", "gain": 0.8} on a beat start
                    {"file": "pop_7e9Is8L.mp3", "word": 14, "gain": 0.55}               on a word onset
                    optional "plus": seconds after that point (trimmed source clock)
                    optional "align": "peak" (default: the sound's loudest sample lands on the frame)
                                      or "onset" (the sound STARTS on the frame; use for cha-ching)
  autoWhoosh      true (default): rotate whooshes on every whip-pan / zoom-blur / push entrance
  noWhoosh        beat ids to skip (always include the hook beat)
Writes: words_trimmed.json, public/audio/{vo_trimmed.wav, vo_trimmed_<speed>.wav, mix.wav}; updates brief
audio/sfx/words. Rules (README production rules): cuts snap to real voice silence (−38 dB), never whisper times;
pauses capped at 0.2 s; loudnorm −11.5 LUFS.
"""
import json, subprocess, sys
from array import array
from pathlib import Path
import numpy as np

W = Path(__file__).resolve().parents[1]
AUD = Path('/mnt/d/$JJFAD/AUDIOS')
MAX_PAUSE, SR, SILENCE_DB = 0.20, 16000, -38.0
SFX_DIR = W / 'sfx'
# Until $W/sfx/<category>/ has files, categories fall back to the sounds we used before (so old mixes don't change).
# A category with no fallback (impact, riser, rewind, paper, rumble, shutter) is skipped with a note.
FALLBACK = {'pop': ['pop_7e9Is8L.mp3'], 'glitch': ['bamboo-hit-sound-effect.mp3'],
            'whoosh': ['woosh_CgcHxGh.mp3', 'woosh_s21KzKN.mp3', 'whoosh-wind.mp3']}
def category_files(cat):
    d = SFX_DIR / cat
    own = sorted(str(f) for f in d.iterdir() if f.suffix.lower() in ('.mp3', '.wav', '.ogg', '.flac')) if d.is_dir() else []
    return own or FALLBACK.get(cat, [])
WHOOSHES = category_files('whoosh')
sys.path.insert(0, str(W / 'renderer' / 'tools'))
import moves

bp = Path(sys.argv[1]).resolve(); HERE = bp.parent; PUB = HERE / 'public'
brief = json.loads(bp.read_text())
vo = Path(brief['vo']); VO = vo if vo.is_absolute() else W / vo
speed, music_gain, fps = brief.get('speed', 1.1), brief.get('musicGain', 0.078), brief.get('fps', 30)
words = json.loads((HERE / 'words.json').read_text())

pcm = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(VO), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                   capture_output=True, check=True).stdout, np.float32)
db = lambda t: 20 * np.log10(np.sqrt((pcm[int(t * SR):int((t + 0.01) * SR)] ** 2).mean() + 1e-12) + 1e-9)
def voice_end(t, limit):
    while t < limit and db(t) > SILENCE_DB: t += 0.01
    return min(t, limit)
def voice_start(t, limit):
    while t - 0.01 > limit and db(t - 0.01) > SILENCE_DB: t -= 0.01
    return max(t, limit)

# final word: take its START from the audio, not whisper. Whisper often glues the closing "So," onto the previous
# word, which hides a ~0.5 s pause from the trimmer (dio_time_villain, creator 2026-12-02: "no pauses").
def _bursts(t0, t1):
    out, t = [], t0
    while t < t1:
        if db(t) > SILENCE_DB:
            if out and t - out[-1][1] <= 0.06: out[-1][1] = t
            else: out.append([t, t])
        t += 0.01
    return out
_b = _bursts(words[-2]['s'], len(pcm) / SR - 0.01)
if len(_b) >= 2 and _b[-1][0] - _b[-2][1] > MAX_PAUSE and _b[-1][0] > words[-2]['s'] + 0.1:
    words[-2] = dict(words[-2], e=round(_b[-2][1] + 0.01, 3))
    words[-1] = dict(words[-1], s=round(_b[-1][0], 3), e=max(words[-1]['e'], round(_b[-1][1] + 0.01, 3)))
    print(f"final word re-timed from audio: starts {words[-1]['s']:.2f}s")

segs, cur = [], 0.0
for i, (a, b) in enumerate(zip(words, words[1:])):
    cap = 0.0 if i == len(words) - 2 and brief.get('closeFinalPause') else MAX_PAUSE
    if str(i + 1) in brief.get('pauseBefore', {}): cap = float(brief['pauseBefore'][str(i + 1)])
    ve, vs = voice_end(a['e'], b['s']), voice_start(b['s'], a['e'])
    if vs - ve > cap:
        segs.append((cur, ve + cap / 2)); cur = vs - cap / 2
# final word: end at its LAST loud 10 ms window (up to 0.3 s past whisper's end), not the first quiet one --
# AI-voice "So" dips mid-word and the old first-quiet rule clipped it to 0.08 s (valentine_right v2, 2026-12-02)
def last_voice(s, limit):
    t, last = s, s
    while t < limit:
        if db(t) > SILENCE_DB: last = t
        t += 0.01
    return last + 0.01
last_end = last_voice(words[-1]['s'], min(words[-1]['e'] + 0.3, len(pcm) / SR - 0.01)) + 0.03
segs.append((cur, last_end)); words[-1] = dict(words[-1], e=round(last_end, 3))

def remap(t):
    out = 0.0
    for s, e in segs:
        if t <= s: return out
        if t <= e: return out + t - s
        out += e - s
    return out
tw = [dict(w, s=round(remap(w['s']), 3), e=round(remap(w['e']), 3)) for w in words]
(HERE / 'words_trimmed.json').write_text(json.dumps(tw, indent=0))
(PUB / 'audio').mkdir(parents=True, exist_ok=True)
vt = PUB / 'audio' / 'vo_trimmed.wav'
fc = ''.join(f'[0]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];' for i, (s, e) in enumerate(segs))
END_TAIL = float(brief.get('endTail', 0.0))
fc += ''.join(f'[a{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=0:a=1' + (f',apad=pad_dur={END_TAIL:.3f}' if END_TAIL > 0 else '') + '[o]'
subprocess.run(['ffmpeg', '-v', 'error', '-i', str(VO), '-filter_complex', fc, '-map', '[o]', '-y', str(vt)], check=True)
print(f'VO {words[-1]["e"]:.2f}s -> {sum(e - s for s, e in segs):.2f}s ({len(segs)} segments)')

E = moves.expand(brief, tw)   # == brief when no beat uses a move
start = {b['id']: tw[b['startWord']]['s'] for b in E['beats']}
rot = {}
def pick(c):
    if 'file' in c: return c['file']
    fs = category_files(c['category'])
    if not fs:
        print(f"note: no sounds in sfx/{c['category']}/ yet and no fallback: cue skipped ({c.get('beat', c.get('word'))})"); return None
    i = rot.get(c['category'], 0); rot[c['category']] = i + 1
    return fs[i % len(fs)]
cues = []  # (file, target_seconds_trimmed_source_clock or None for atZero, gain, align)
for c in E.get('sfxPlan', []):
    f = pick(c)
    if f is None: continue
    if c.get('atZero'): cues.append((f, None, c['gain'], 'zero')); continue
    t = start[c['beat']] if 'beat' in c else tw[c['word']]['s']
    cues.append((f, t + c.get('plus', 0.0), c['gain'], c.get('align', 'peak')))
if brief.get('autoWhoosh', True):
    skip, k = set(brief.get('noWhoosh', [])), 0
    for b in E['beats']:
        if b['layers'][0].get('entrance', {}).get('type') in ('whip-pan', 'zoom-blur', 'push') and b['id'] not in skip:
            cues.append((WHOOSHES[k % len(WHOOSHES)], start[b['id']], 0.5, 'peak')); k += 1

peaks, out = {}, []
for f, target, gain, align in cues:
    if f not in peaks:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(AUD / f), '-f', 'f32le', '-ac', '2', '-ar', '48000', 'pipe:1'],
                             capture_output=True, check=True).stdout
        smp = array('f'); smp.frombytes(raw)
        peaks[f] = (max(range(len(smp)), key=lambda i: abs(smp[i])) // 2) / 48000
    if align == 'zero':
        at, frame = 0.0, 0
    else:
        frame = round(target / speed * fps)
        at = max(0.0, frame / fps - (peaks[f] if align == 'peak' else 0.0))
    d = round(at * 48000)
    out.append({'file': f, 'at': d / 48000, 'gain': gain, 'peakOffset': peaks[f], 'peakAt': d / 48000 + peaks[f],
                'targetFrame': frame, 'delaySamples': d, 'alignment': align})
overlap = [c['file'] for c in out if c['alignment'] != 'zero' and c['at'] < 0.25]
if overlap: print('WARNING: sounds inside the first 0.25 s besides the intro:', overlap)

vt_play = vt
if speed != 1.0:
    vt_play = PUB / 'audio' / f'vo_trimmed_{round(speed * 100):03d}.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(vt), '-af', f'atempo={speed}', '-c:a', 'pcm_s16le', '-y', str(vt_play)], check=True)
ins = ['-i', str(vt_play), '-ss', '1.95', '-i', str(AUD / 'Feel The Funk - Jimmy Fontanez_Media Right Productions.mp3')]
fc = f'[0]aresample=48000,aformat=channel_layouts=stereo[v];[1]aresample=48000,aformat=channel_layouts=stereo,volume={music_gain}[m];'
for i, c in enumerate(out):
    ins += ['-i', str(AUD / c['file'])]
    fc += f"[{i+2}]aresample=48000,aformat=channel_layouts=stereo,volume={c['gain']},adelay={c['delaySamples']}S|{c['delaySamples']}S[s{i}];"
fc += '[v][m]' + ''.join(f'[s{i}]' for i in range(len(out))) + f'amix=inputs={len(out)+2}:duration=first:normalize=0,loudnorm=I=-11.5:TP=-1:LRA=11,aresample=48000'
mix = PUB / 'audio' / 'mix.wav'
subprocess.run(['ffmpeg', '-v', 'error', *ins, '-filter_complex', fc, '-c:a', 'pcm_s16le', '-y', str(mix)], check=True)

# layers may say "delayWord": N (appear on word N); resolve to seconds on the trimmed clock (re-runnable)
for b in brief['beats'] + (E['beats'] if E is not brief else []):
    for L in b.get('layers', []):   # move beats have no layers in the authored brief
        if 'delayWord' in L:
            L['delay'] = round(tw[L['delayWord']]['s'] - tw[b['startWord']]['s'], 3)
if E is not brief:
    (HERE / 'brief.expanded.json').write_text(json.dumps(E, indent=1, ensure_ascii=False))
brief['words'] = 'words_trimmed.json'; brief['tailSeconds'] = END_TAIL
brief['audio'] = {'src': 'audio/mix.wav', 'speedBaked': speed != 1.0, 'volume': 1,
                  'notes': f'tools/trim_and_mix.py: {len(segs)} segments, pauses ≤{MAX_PAUSE}s, voice-only {speed}x, music x{music_gain} from 1.95 s, '
                           f'{len(out)} SFX, loudnorm -11.5'}
brief['sfx'] = out
bp.write_text(json.dumps(brief, indent=1, ensure_ascii=False))
print('sfx:', len(out), '| last word ends', tw[-1]['e'])
