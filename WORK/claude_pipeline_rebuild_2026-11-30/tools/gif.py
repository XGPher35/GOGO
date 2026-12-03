#!/usr/bin/env python3
"""Wrapper: run remotion_template/tools/gif_search.py with MEMES = $W/memes (library/ is read-only). Same args."""
import runpy, sys
from pathlib import Path
W = Path(__file__).resolve().parents[1]
sys.argv[0] = 'gif_search.py'
g = runpy.run_path('/mnt/d/$JJFAD/WORK/remotion_template/tools/gif_search.py', run_name='not_main')
g['MEMES'] = W / 'memes'
g['main'].__globals__['MEMES'] = W / 'memes'
g['main']()
