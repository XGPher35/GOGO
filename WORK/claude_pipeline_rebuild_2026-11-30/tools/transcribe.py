#!/usr/bin/env python3
"""Word timings for a VO with faster-whisper base (local, free).

Usage:  python tools/transcribe.py <vo.wav> <out words.json> [--script script_text.txt] [--prompt "Araki, Diavolo, JoJo"]

- Decodes with ffmpeg first (works around the av decode bug).
- Prints every word with its index and start time. Beats in brief.json point at these indices.
- Flags the known whisper failure modes so you fix words.json BEFORE trimming:
    * several trailing words sharing one timestamp = hallucinated words after the real end (delete them;
      re-transcribe only the last 2 s to find where the real final "So" is)
    * word count far from the script's
Fix misheard words in words.json directly (keep "s"/"e"); captions use the text, with captionFixes in brief.json.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument('wav'); ap.add_argument('out'); ap.add_argument('--script'); ap.add_argument('--prompt', default='Araki, JoJo.')
a = ap.parse_args()
model_dir = next(Path('/mnt/d/$JJFAD/WORK/video_research/models/models--Systran--faster-whisper-base/snapshots').iterdir())
pcm = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.wav, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                                   capture_output=True, check=True).stdout, np.float32)
segs, _ = WhisperModel(str(model_dir), device='cpu', compute_type='int8').transcribe(
    pcm, word_timestamps=True, language='en', initial_prompt=a.prompt)
w = [{'word': x.word.strip(), 's': round(x.start, 3), 'e': round(x.end, 3)} for s in segs for x in s.words]
Path(a.out).write_text(json.dumps(w, indent=0))
print(' '.join(x['word'] for x in w)); print()
print(' '.join(f"{i}:{x['word']}@{x['s']:.2f}" for i, x in enumerate(w)))
dup = 0
for x in reversed(w[:-1]):
    if x['s'] == w[-1]['s']: dup += 1
    else: break
if dup >= 2: print(f'\nWARNING: last {dup + 1} words share one timestamp ({w[-1]["s"]}s): probably hallucinated, delete them', file=sys.stderr)
if a.script:
    n = len(Path(a.script).read_text().split())
    if abs(n - len(w)) > 3: print(f'\nWARNING: {len(w)} words transcribed vs {n} in the script: check for missing/extra words', file=sys.stderr)
