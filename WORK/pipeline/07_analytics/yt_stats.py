#!/usr/bin/env python3
"""Equal-age stats for every upload on the own channel -> catalog/uploads.csv (+ retention curves).

Stdlib only, no LLM calls. Auth via yt_api.py (run `yt_api.py auth` once).

  yt_stats.py ROOT                 all uploads
  yt_stats.py ROOT --video ID ...  only these videos (other rows in uploads.csv are kept)

How windows work: the Analytics API reports per day (Pacific time). For each video, the daily rows are
summed over the first 1 / 3 / 7 / 28 days, counting the upload day as day 1, so every video is read at
the same age no matter when this runs. Day 1 is a partial day (it depends on the upload hour).
A window is left blank until it is complete: upload day + N - 1 <= today - LAG_DAYS (data lag).
"life" = everything up to the data cut-off. Retention is the lifetime curve at the time of the run.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, re, sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yt_api  # noqa: E402

PT = ZoneInfo("America/Los_Angeles")
LAG_DAYS = 3
# Kept by hand (or by used_quotes.py / hook tagging), never overwritten by a refresh:
# quote_ids = quotes.csv IDs the upload used (used-quote registry; score_ideas.py excludes them)
# hook_mode = A real logged question / B "was asked about" paraphrase / C afterword or note; opening_type = first-line form
HAND_COLS = ("quote_ids", "hook_mode", "opening_type", "remake_of", "remake_gap_days", "test_arm")
WINDOWS = [("d1", 1), ("d3", 3), ("d7", 7), ("d28", 28), ("life", None)]
DAY_METRICS = ["views", "engagedViews", "estimatedMinutesWatched", "likes", "shares", "comments",
               "subscribersGained", "subscribersLost"]
DATA = "https://www.googleapis.com/youtube/v3/"


def iso_dur(s):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def list_uploads():
    ch = yt_api.get(DATA + "channels", part="contentDetails", mine="true")["items"][0]
    pl, ids, tok = ch["contentDetails"]["relatedPlaylists"]["uploads"], [], None
    while True:
        p = dict(part="contentDetails", playlistId=pl, maxResults=50)
        if tok:
            p["pageToken"] = tok
        r = yt_api.get(DATA + "playlistItems", **p)
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            return ids


def video_meta(ids):
    out = {}
    for i in range(0, len(ids), 50):
        r = yt_api.get(DATA + "videos", part="snippet,contentDetails,status", id=",".join(ids[i:i + 50]))
        for v in r["items"]:
            pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            out[v["id"]] = {"title": v["snippet"]["title"], "published_utc": pub.isoformat(),
                            "pub_day_pt": pub.astimezone(PT).date(),
                            "duration_s": iso_dur(v["contentDetails"]["duration"]),
                            "privacy": v["status"]["privacyStatus"]}
    return out


def daily(vid, start, end):
    r = yt_api.report(startDate=str(start), endDate=str(end), dimensions="day",
                      metrics=",".join(DAY_METRICS), filters="video==" + vid, sort="day")
    cols = [h["name"] for h in r["columnHeaders"]]
    return [dict(zip(cols, row)) for row in r.get("rows", [])]


def summarise(days, dur):
    s = {m: sum(float(d[m]) for d in days) for m in DAY_METRICS}
    v, e = s["views"], s["engagedViews"]
    # per engaged view, which is how YouTube's averageViewDuration is computed (it matches the API's own value)
    avg_s = s["estimatedMinutesWatched"] * 60 / e if e else 0
    return {"views": int(v), "engaged": int(e),
            "engaged_rate": round(e / v, 4) if v else "",
            "avg_view_s": round(avg_s, 1) if e else "",
            "avg_view_pct": round(100 * avg_s / dur, 1) if e and dur else "",
            "likes": int(s["likes"]), "like_rate": round(s["likes"] / v, 4) if v else "",
            "shares": int(s["shares"]), "comments": int(s["comments"]),
            "subs_net": int(s["subscribersGained"] - s["subscribersLost"]),
            "subs_per_1k": round(1000 * (s["subscribersGained"] - s["subscribersLost"]) / v, 3) if v else ""}


def retention(vid, end, path):
    r = yt_api.report(startDate="2020-01-01", endDate=str(end), dimensions="elapsedVideoTimeRatio",
                      metrics="audienceWatchRatio,relativeRetentionPerformance", filters="video==" + vid)
    rows = r.get("rows", [])
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["elapsed_ratio", "audience_watch_ratio", "relative_retention"])
        w.writerows(rows)

    def at(x):
        return min(rows, key=lambda r: abs(r[0] - x)) if rows else None

    def mean_rel(a, b):
        sel = [r[2] for r in rows if a <= r[0] <= b]
        return round(sum(sel) / len(sel), 3) if sel else ""

    p = {k: at(x) for k, x in (("start", 0.01), ("q1", 0.25), ("mid", 0.5), ("end", 1.0))}
    return {"ret_start": round(p["start"][1], 3) if rows else "", "ret_q1": round(p["q1"][1], 3) if rows else "",
            "ret_mid": round(p["mid"][1], 3) if rows else "", "ret_end": round(p["end"][1], 3) if rows else "",
            "rel_first_q": mean_rel(0, 0.25), "rel_last_q": mean_rel(0.75, 1.0), "ret_points": len(rows)}


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    root = a[0]
    only = a[a.index("--video") + 1:] if "--video" in a else None
    out_csv = fr_paths.at(root).cat("uploads.csv")
    ret_dir = fr_paths.at(root).retention
    os.makedirs(ret_dir, exist_ok=True)

    upload_no = {}
    pj = fr_paths.at(root).cat("projects.csv")
    if os.path.exists(pj):
        upload_no = {r["video_id"]: r["upload_no"] for r in csv.DictReader(open(pj, encoding="utf-8")) if r["video_id"]}

    today_pt = datetime.now(timezone.utc).astimezone(PT).date()
    cutoff = today_pt - timedelta(days=LAG_DAYS)
    ids = only or list_uploads()
    meta = video_meta(ids)

    rows, failed = {}, []
    if os.path.exists(out_csv):
        rows = {r["video_id"]: r for r in csv.DictReader(open(out_csv, encoding="utf-8"))}
    for n, vid in enumerate(ids, 1):
        m = meta.get(vid)
        if not m:
            print(f"skip {vid}: not found"); continue
        pub = m["pub_day_pt"]
        try:
            days = daily(vid, pub, max(pub, cutoff)) if pub <= cutoff else []
            ret = retention(vid, today_pt, os.path.join(ret_dir, vid + ".csv"))
        except yt_api.ApiError as e:
            print(f"[{n}/{len(ids)}] {vid} FAILED, row kept as before: {str(e)[:120]}")
            failed.append(vid); continue
        row = {"video_id": vid, "upload_no": upload_no.get(vid, ""), "title": m["title"],
               "published_utc": m["published_utc"], "duration_s": m["duration_s"], "privacy": m["privacy"],
               "age_days": (today_pt - pub).days + 1, "data_through": str(cutoff), "fetched": str(today_pt)}
        for name, n_days in WINDOWS:
            last = cutoff if n_days is None else pub + timedelta(days=n_days - 1)
            done = last <= cutoff and pub <= cutoff
            s = summarise([d for d in days if date.fromisoformat(d["day"]) <= last], m["duration_s"]) if done else {}
            for k in ("views", "engaged", "engaged_rate", "avg_view_s", "avg_view_pct", "likes", "like_rate",
                      "shares", "comments", "subs_net", "subs_per_1k"):
                row[f"{name}_{k}"] = s.get(k, "")
        row.update(ret)
        for k in HAND_COLS:  # hand-kept registry columns survive every refresh
            row[k] = rows.get(vid, {}).get(k, "")
        rows[vid] = row
        print(f"[{n}/{len(ids)}] {vid} d7 views={row['d7_views']} engaged={row['d7_engaged_rate']} {m['title'][:40]}")

    ordered = sorted(rows.values(), key=lambda r: r["published_utc"])
    fields = list(dict.fromkeys(k for r in ordered for k in r))
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(ordered)
    print(f"Wrote {len(ordered)} rows to {out_csv}; retention curves in {ret_dir}")
    if failed:
        print("Failed (re-run with --video):", " ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
