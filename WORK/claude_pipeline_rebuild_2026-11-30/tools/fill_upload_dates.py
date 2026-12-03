#!/usr/bin/env python3
"""Fill missing upload dates for radar Shorts (read-only on the radar file).
Reads WORK/radar/data/viral_latest.csv, looks up rows with no 'published' via yt-dlp,
appends results to analytics/competitor_dates_<day>.csv (resumable: skips ids already done).
Zero tokens. Sleeps between calls to avoid HTTP 429."""
import csv, subprocess, sys, time, os
SRC = '/mnt/d/$JJFAD/WORK/radar/data/viral_latest.csv'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'analytics/competitor_dates_2026-12-03.csv'
done = set()
if os.path.exists(OUT):
    done = {r['video_id'] for r in csv.DictReader(open(OUT))}
rows = [r for r in csv.DictReader(open(SRC)) if not r['published'] and r['video_id'] not in done]
new = not os.path.exists(OUT)
f = open(OUT, 'a', newline=''); w = csv.writer(f)
if new: w.writerow(['video_id', 'published', 'views_now', 'status'])
print(f'{len(rows)} to look up', flush=True)
fails = 0
for i, r in enumerate(rows, 1):
    try:
        p = subprocess.run(['yt-dlp', '--skip-download', '--no-warnings', '--print', '%(upload_date)s|%(view_count)s',
                            f"https://www.youtube.com/shorts/{r['video_id']}"], capture_output=True, text=True, timeout=60)
        out = p.stdout.strip().splitlines()
        if p.returncode == 0 and out:
            d, v = out[-1].split('|'); d = f'{d[:4]}-{d[4:6]}-{d[6:]}' if len(d) == 8 else ''
            w.writerow([r['video_id'], d, v, 'ok']); fails = 0
        else:
            err = (p.stderr or '').strip().splitlines()[-1:] or ['?']
            w.writerow([r['video_id'], '', '', 'err:' + err[0][:80]])
            fails += 1
            if '429' in err[0]: time.sleep(120)
    except subprocess.TimeoutExpired:
        w.writerow([r['video_id'], '', '', 'timeout']); fails += 1
    f.flush()
    if i % 50 == 0: print(f'{i}/{len(rows)}', flush=True)
    if fails >= 15: print('15 failures in a row, stopping (rerun later to resume)', flush=True); break
    time.sleep(1.5)
print('done', flush=True)
