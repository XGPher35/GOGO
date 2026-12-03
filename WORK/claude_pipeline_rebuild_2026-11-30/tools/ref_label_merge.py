#!/usr/bin/env python3
"""Merge a Haiku shot-label file into shots.json (no-census mode of tools/ref_analyze.py).
Usage: python tools/ref_label_merge.py <out_dir>      reads <out_dir>/labels.json {"<shot i>": {"type","layout","face","what"}}"""
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); S = json.loads((d / 'shots.json').read_text()); L = json.loads((d / 'labels.json').read_text())
for sh in S['shots']:
    lab = L.get(str(sh['i']))
    if lab: sh.update({k: lab[k] for k in ('type', 'layout', 'face', 'what') if k in lab})
(d / 'shots.json').write_text(json.dumps(S, indent=1, ensure_ascii=False))
print('labelled', sum(1 for sh in S['shots'] if sh['type'] != '?'), 'of', len(S['shots']))
