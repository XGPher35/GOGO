#!/usr/bin/env python3
"""Build small local proxies (default 480p HEVC) for browsing, scene detection and tagging.

usage: python3 WORK/storage/proxy.py '/mnt/d/$JJFAD' sbr_e09 [sbr_e01 ...] [--all-episodes] [--height 480] [--cpu]
GPU (NVENC) by default: almost no CPU load. --cpu forces libx265 at low priority with 4 threads.
Proxies go to library/proxies/<asset_id>_<h>p.mp4 and are listed in catalog/proxies.csv.
Proxies are regenerable, so they never need a backup.
"""
import csv, datetime, os, subprocess, sys, time
from kitlib import FFMPEG, cat, gpu_ok, load_assets, master_path, proxy_path

root = sys.argv[1]
args = [a for a in sys.argv[2:] if not a.startswith('--')]
height = int(sys.argv[sys.argv.index('--height') + 1]) if '--height' in sys.argv else 480
if '--height' in sys.argv:
    args.remove(str(height))
if '--all-episodes' in sys.argv:
    args += [k for k, a in load_assets(root).items() if a['category'] == 'anime_episode']
use_gpu = gpu_ok() and '--cpu' not in sys.argv

log = cat(root, 'proxies.csv')
new = not os.path.exists(log)
for aid in args:
    src, a = master_path(root, aid)
    out = proxy_path(root, aid, height)
    if os.path.exists(out):
        print(f'{aid}: proxy exists'); continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    gpu_v = ['-hwaccel', 'cuda', '-i', src, '-vf', f'scale=-2:{height}', '-c:v', 'hevc_nvenc', '-preset', 'p5', '-rc', 'vbr', '-cq', '34', '-maxrate', '450k', '-bufsize', '900k']
    cpu_v = ['-threads', '4', '-i', src, '-vf', f'scale=-2:{height}', '-c:v', 'libx265', '-preset', 'fast', '-crf', '30',
             '-x265-params', 'pools=4:log-level=error:vbv-maxrate=450:vbv-bufsize=900']
    # first video + first audio only: MKVs carry subtitle tracks and font attachments that MP4 can't hold
    tail = ['-map', '0:v:0', '-map', '0:a:0?', '-sn', '-dn', '-c:a', 'aac', '-b:a', '48k', '-ac', '1',
            '-tag:v', 'hvc1', '-movflags', '+faststart', out]
    t0 = time.time()
    try:
        subprocess.run(FFMPEG + (gpu_v if use_gpu else cpu_v) + tail, check=True)
    except subprocess.CalledProcessError:
        if not use_gpu:
            raise
        # NVENC/CUDA can fail after laptop suspend. Don't silently burn CPU: stop and say how to fix it.
        raise SystemExit(f'{aid}: GPU encode failed (CUDA not starting, usually after suspend). Fix: '
                         "'sudo rmmod nvidia_uvm && sudo modprobe nvidia_uvm' (or reboot), then re-run. "
                         'Or pass --cpu to use the CPU (x265, 4 threads, low priority, ~7 min per episode).')
    s_in, s_out = os.path.getsize(src), os.path.getsize(out)
    print(f'{aid}: {s_in / 1e6:.0f} MB -> {s_out / 1e6:.0f} MB ({s_out / s_in:.0%}) in {time.time() - t0:.0f}s via {"GPU" if use_gpu else "CPU"}')
    with open(log, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(['asset_id', 'proxy', 'height', 'bytes', 'master_bytes', 'made_at']); new = False
        w.writerow([aid, os.path.relpath(out, root), height, s_out, s_in, datetime.datetime.now().isoformat(timespec='seconds')])
