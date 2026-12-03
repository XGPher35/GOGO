#!/usr/bin/env python3
"""compete_check.py: who else posted this idea, and WHEN? (zero tokens; a Haiku agent judges the output)

Usage:
  python3 tools/compete_check.py --out plans/<slug>/compete_check.md \
      --q "araki dragon ball" --q "jojo dragon ball tournament" [--n 25] [--days 60]

For each query: YouTube search (Shorts-length filter) -> keep videos <= 3 min -> look up each one's
upload date + views (one yt-dlp call each, ~1.5 s apart) -> a table sorted newest first, with views/day.
Rules for the verdict: COMPETE_CHECK.md (next to PIPELINE_new_video.md).
"""
import argparse, datetime as dt, subprocess, time, urllib.parse

ap = argparse.ArgumentParser()
ap.add_argument('--q', action='append', required=True)
ap.add_argument('--n', type=int, default=25, help='search results per query')
ap.add_argument('--days', type=int, default=60, help='only list videos uploaded in the last N days (older go in a short footer)')
ap.add_argument('--out', required=True)
a = ap.parse_args()

def ytdlp(args, timeout=90):
    p = subprocess.run(['yt-dlp', '--no-warnings', *args], capture_output=True, text=True, timeout=timeout)
    return p.stdout.strip().splitlines(), p.stderr

found = {}
for q in a.q:
    url = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote_plus(q) + '&sp=EgIYAQ%253D%253D'  # under 4 min
    lines, err = ytdlp(['--flat-playlist', '--playlist-end', str(a.n), '--print',
                        '%(id)s|%(duration)s|%(view_count)s|%(channel)s|%(title)s', url])
    for ln in lines:
        vid, dur, views, ch, title = (ln.split('|', 4) + [''] * 5)[:5]
        if len(vid) != 11: continue  # channel rows etc.
        try:
            if float(dur) > 180: continue
        except ValueError:
            pass
        found.setdefault(vid, {'id': vid, 'channel': ch, 'title': title, 'views': views, 'queries': set()})['queries'].add(q)
    time.sleep(1.5)

today = dt.date.today()
for v in found.values():
    lines, err = ytdlp(['--skip-download', '--print', '%(upload_date)s|%(view_count)s', f"https://www.youtube.com/shorts/{v['id']}"], 60)
    v['date'] = None
    if lines and '|' in lines[-1]:
        d, views = lines[-1].split('|')
        if len(d) == 8:
            v['date'] = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
        v['views'] = views
    if '429' in err: time.sleep(60)
    time.sleep(1.5)

def iv(x):
    try: return int(x)
    except (TypeError, ValueError): return 0

rows = sorted(found.values(), key=lambda v: v['date'] or dt.date(1900, 1, 1), reverse=True)
recent = [v for v in rows if v['date'] and (today - v['date']).days <= a.days]
older = [v for v in rows if v not in recent]
out = [f"# Competition check ({today}, queries: {'; '.join(a.q)})", '',
       f"{len(found)} Shorts found; {len(recent)} uploaded in the last {a.days} days.", '',
       '| uploaded | days ago | views | views/day | channel | title |', '|---|--:|--:|--:|---|---|']
for v in recent:
    age = max((today - v['date']).days, 1)
    out.append(f"| {v['date']} | {age} | {iv(v['views']):,} | {iv(v['views']) // age:,} | {v['channel']} | {v['title']} |")
out += ['', f'Older or undated ({len(older)}), biggest 10:']
for v in sorted(older, key=lambda v: iv(v['views']), reverse=True)[:10]:
    out.append(f"- {v['date'] or '?'} · {iv(v['views']):,} · {v['channel']} · {v['title']}")
open(a.out, 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
