#!/usr/bin/env python3
"""Aggregate latest snapshots into per-topic demand. Usage: topics.py R"""
import json, math, os, re
from _common import *

R = root()
D = demand_dir(R)
LEX = json.load(open(os.path.join(FEEDS_DIR, "topics_lexicon.json")))
topics = {}
for cat, names in LEX.items():
    for name, aliases in names.items():
        pat = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(a) for a in sorted(aliases, key=len, reverse=True)) + r")(?![a-z0-9])", re.I)
        topics[(cat, name)] = {"pat": pat, "vpd": 0.0, "yt_n": 0, "rscore": 0, "rn": 0, "news": 0,
                               "src": set(), "ex": []}

def num(x):
    try: return float(x)
    except Exception: return 0.0

def add_ex(t, tag, title):
    if len(t["ex"]) < 3 and title not in [e.split("] ", 1)[1] for e in t["ex"]]:
        t["ex"].append(f"[{tag}] {title}")

used = {}
for key, prefix in (("yt", "yt"), ("reddit", "reddit"), ("news", "news")):
    p = latest(R, prefix)
    used[key] = os.path.basename(p) if p else "none"
    for r in read_csv(p):
        title = r.get("title") or ""
        for t in topics.values():
            if not t["pat"].search(title):
                continue
            if key == "yt":
                if r.get("role") != "competitor":
                    continue
                t["vpd"] += num(r.get("views_per_day")); t["yt_n"] += 1; t["src"].add("youtube")
                add_ex(t, r.get("channel", "yt"), title)
            elif key == "reddit":
                t["rscore"] += num(r.get("score")); t["rn"] += 1; t["src"].add("reddit")
                add_ex(t, "r/" + r.get("subreddit", ""), title)
            else:
                t["news"] += 1; t["src"].add("news")
                add_ex(t, r.get("source", "news"), title)

rows = []
for (cat, name), t in topics.items():
    if not t["src"]:
        continue
    rows.append({"topic": name, "category": cat, "yt_views_per_day": round(t["vpd"]), "yt_videos": t["yt_n"],
                 "reddit_score": int(t["rscore"]), "reddit_posts": t["rn"], "news_count": t["news"],
                 "sources": "+".join(sorted(t["src"])), "example_titles": " || ".join(t["ex"])})
# demand score: each signal log-scaled, normalised by the max for that signal, weighted 50/30/20
mx = {k: max([math.log1p(r[k]) for r in rows] + [1e-9]) for k in ("yt_views_per_day", "reddit_score", "news_count")}
for r in rows:
    s = (0.5 * math.log1p(r["yt_views_per_day"]) / mx["yt_views_per_day"]
         + 0.3 * math.log1p(r["reddit_score"]) / mx["reddit_score"]
         + 0.2 * math.log1p(r["news_count"]) / mx["news_count"])
    r["demand_score"] = round(100 * s, 1)
rows.sort(key=lambda r: -r["demand_score"])
cols = ["topic", "category", "demand_score", "yt_views_per_day", "yt_videos", "reddit_score",
        "reddit_posts", "news_count", "sources", "example_titles"]
out = os.path.join(D, f"demand_topics_{today()}.csv")
write_csv(out, cols, rows)
print(f"topics: {len(rows)} topics from {used} -> {os.path.basename(out)}")
