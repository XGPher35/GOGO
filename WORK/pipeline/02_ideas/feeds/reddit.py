#!/usr/bin/env python3
"""Top/hot posts from JoJo subreddits via public .json. Usage: reddit.py R"""
import json, os, time, datetime as dt
from _common import *

R = root()
D = demand_dir(R)
SUBS = ["StardustCrusaders", "ShitPostCrusaders"]
LISTINGS = [("top", "day"), ("top", "week"), ("hot", None)]
posts = {}
status = []
blocked = None
first = True
for sub in SUBS:
    for kind, t in LISTINGS:
        if blocked:
            break
        if not first:
            time.sleep(3)
        first = False
        url = f"https://www.reddit.com/r/{sub}/{kind}.json?limit=50&raw_json=1" + (f"&t={t}" if t else "")
        code, body = http_get(url)
        status.append(f"{sub}/{kind}{'-' + t if t else ''}:{code}")
        if code in (403, 429):
            blocked = code
            break
        if code != 200:
            continue
        try:
            children = json.loads(body)["data"]["children"]
        except Exception:
            continue
        for ch in children:
            d = ch["data"]
            key = d["id"]
            lst = f"{kind}-{t}" if t else kind
            if key in posts:
                posts[key]["listings"] += "|" + lst
                continue
            posts[key] = {"snapshot": today(), "subreddit": sub, "id": key, "title": d.get("title"),
                          "score": d.get("score"), "comments": d.get("num_comments"),
                          "flair": d.get("link_flair_text") or "",
                          "url": "https://www.reddit.com" + d.get("permalink", ""),
                          "created": dt.datetime.fromtimestamp(d.get("created_utc", 0), dt.timezone.utc).isoformat(timespec="minutes"),
                          "listings": lst}
cols = ["snapshot", "subreddit", "id", "title", "score", "comments", "flair", "url", "created", "listings"]
out = os.path.join(D, f"reddit_{today()}.csv")
write_csv(out, cols, list(posts.values()))
print(f"reddit: {len(posts)} posts ({', '.join(status)})"
      + (f", BLOCKED by HTTP {blocked}, stopped" if blocked else "") + f" -> {os.path.basename(out)}")
