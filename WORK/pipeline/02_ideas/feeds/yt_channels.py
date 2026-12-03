#!/usr/bin/env python3
"""Recent Shorts per channel via yt-dlp. Usage: yt_channels.py R"""
import json, os, random, re, subprocess, sys, time, datetime as dt
from _common import *

R = root()
D = demand_dir(R)
CFG = json.load(open(os.path.join(FEEDS_DIR, "channels.json")))
CACHE_PATH = os.path.join(D, "yt_cache.json")
MAX_CALLS = 200
LIST_N = 30          # newest shorts looked at per channel
FRESH_DAYS = 14
REFRESH_EVERY_H = 20  # don't re-fetch a young video more than once per ~day
YTDLP = ["yt-dlp", "--ignore-config", "--no-update", "--no-warnings"]

cache = json.load(open(CACHE_PATH)) if os.path.exists(CACHE_PATH) else {}
now = time.time()
calls = 0
blocked = False

def pause():
    time.sleep(random.uniform(2, 4))

def run(args, timeout=90):
    global calls, blocked
    calls += 1
    try:
        p = subprocess.run(YTDLP + args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    if p.returncode != 0 and re.search(r"429|Too Many Requests", p.stderr):
        blocked = True
        return None
    if p.returncode != 0:
        print("  yt-dlp error:", p.stderr.strip().splitlines()[-1][:120] if p.stderr.strip() else "?", file=sys.stderr)
        return None
    return p.stdout

chans = [dict(c, role="own") for c in CFG["own"]] + [dict(c, role="competitor") for c in CFG["competitors"]]

# 1) listings
listing = {}   # channel name -> [video ids newest first]
for c in chans:
    if blocked or calls >= MAX_CALLS:
        break
    out = run(["--flat-playlist", "-J", "--playlist-end", str(LIST_N),
               f"https://www.youtube.com/{c['handle']}/shorts"], timeout=120)
    pause()
    if not out:
        print(f"  listing failed: {c['name']}", file=sys.stderr)
        continue
    j = json.loads(out)
    listing[c["name"]] = [e["id"] for e in j.get("entries", []) if e.get("id")]
    for e in j.get("entries", []):          # flat view counts as fallback data
        if e.get("id") and e["id"] not in cache:
            cache[e["id"]] = {"_flat": True, "title": e.get("title"), "views": e.get("view_count"),
                              "duration": e.get("duration"), "fetched": 0}

# 2) metadata for new or young ids, round-robin across channels so the cap is shared
def needs(vid):
    m = cache.get(vid, {})
    if m.get("_flat") or "ts" not in m:
        return True
    young = (now - m["ts"]) < FRESH_DAYS * 86400
    return young and (now - m.get("fetched", 0)) > REFRESH_EVERY_H * 3600

queues = [[v for v in ids if needs(v)] for ids in listing.values()]
order = []
while any(queues):
    for q in queues:
        if q:
            order.append(q.pop(0))
todo_n = len(order)
done = 0
for vid in order:
    if blocked or calls >= MAX_CALLS:
        break
    out = run(["--skip-download", "-j", f"https://www.youtube.com/shorts/{vid}"])
    pause()
    if not out:
        continue
    j = json.loads(out)
    ts = j.get("timestamp")
    if not ts and j.get("upload_date"):
        ts = dt.datetime.strptime(j["upload_date"], "%Y%m%d").replace(tzinfo=dt.timezone.utc).timestamp()
    cache[vid] = {"title": j.get("title"), "ts": ts, "upload_date": j.get("upload_date"),
                  "views": j.get("view_count"), "likes": j.get("like_count"),
                  "comments": j.get("comment_count"), "duration": j.get("duration"),
                  "fetched": now}
    done += 1
json.dump(cache, open(CACHE_PATH, "w"))

# 3) snapshot
rows = []
for c in chans:
    for vid in listing.get(c["name"], []):
        m = cache.get(vid)
        if not m:
            continue
        ts = m.get("ts")
        age_h = round((now - ts) / 3600, 1) if ts else ""
        views = m.get("views")
        vpd = round(views / (max(age_h, 6) / 24), 1) if (ts and views is not None) else ""
        rows.append({"snapshot": today(), "channel": c["name"], "role": c["role"], "video_id": vid,
                     "title": m.get("title"), "upload_date": m.get("upload_date") or "",
                     "age_hours": age_h, "views": views if views is not None else "",
                     "likes": m.get("likes") if m.get("likes") is not None else "",
                     "comments": m.get("comments") if m.get("comments") is not None else "",
                     "duration": m.get("duration") or "", "views_per_day": vpd,
                     "url": f"https://www.youtube.com/shorts/{vid}"})
cols = ["snapshot", "channel", "role", "video_id", "title", "upload_date", "age_hours", "views",
        "likes", "comments", "duration", "views_per_day", "url"]
out_path = os.path.join(D, f"yt_{today()}.csv")
write_csv(out_path, cols, rows)
full = sum(1 for r in rows if r["age_hours"] != "")
print(f"yt: {len(rows)} rows ({full} with full metadata), {done}/{todo_n} metadata fetched, "
      f"{calls} calls{', STOPPED on 429' if blocked else ''} -> {os.path.basename(out_path)}")
