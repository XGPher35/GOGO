#!/usr/bin/env python3
"""Learn shrunk per-tag lifts from own uploads -> WORK/pipeline/07_analytics/topic_lifts.json. Stdlib, no LLM calls.

  learn_weights.py ROOT [--min-upload 16] [--k 5] [--window d7|d3|d1]

Inputs: catalog/uploads.csv (yt_stats.py) + catalog/upload_tags.csv (topic_types.md rubric)
+ catalog/own_depth/own_craft.csv (read-only; pace + answer/payoff cues; catalog/own_depth/labels_manual.csv overrides the cues when present).
Training rows: upload_no >= --min-upload (earlier uploads are confounded by channel growth) with a complete window (default d7).
For each tag value (topic_type, subject, title_form, part, pace, answer, payoff):
  pace = wpm_speech_span bin (slow < 225 <= mid < 245 <= fast); answer = first answer s (<=5, 5-10, >10);
  payoff = payoff time s (<=10, 10-20, >20); '?' = no value. Also prints Spearman rho of wpm vs views / hook.
  views_lift = 10 ** (w * (median log10 d7 views of the group - overall median)), w = n / (n + k)
  hook_delta = w * (mean rel_first_q of the group - overall mean)
Small groups shrink toward 1.0 / 0.0. Not wired into score_ideas.py yet; review the table first.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, json, math, os, re, statistics as st, sys

QUESTION = re.compile(r"^(why|how|is|did|who|where|what|was|does)\b", re.I)


def title_form(title, creator="Araki"):
    t = title.strip()
    if t.lower().startswith(creator.lower()):
        return "creator_claim"
    return "question" if QUESTION.match(t) else "other"


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def bins(v, cuts, names):
    if v is None:
        return "?"
    for c, n in zip(cuts, names):
        if v < c:
            return n
    return names[-1]


def craft(root):
    """video_id -> (wpm, first_answer_s, payoff_s). Manual labels (codex-competitors) win over automated cues."""
    d = os.path.join(fr_paths.at(root).cat("own_depth"))
    out = {}
    p = os.path.join(d, "own_craft.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            ans = fnum(r.get("first_answer_reviewed_s")) or fnum(r.get("first_answer_s"))
            out[r["video_id"]] = [fnum(r.get("wpm_speech_span")), ans, fnum(r.get("payoff_time_s"))]
    m = os.path.join(d, "labels_manual.csv")
    if os.path.exists(m):
        for r in csv.DictReader(open(m, encoding="utf-8")):
            o = out.setdefault(r.get("video_id", ""), [None, None, None])
            a = fnum(r.get("first_answer_s")); py = fnum(r.get("payoff_s") or r.get("payoff_time_s"))
            if a is not None: o[1] = a
            if py is not None: o[2] = py
    return out


def rho(xs, ys):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
        for n, i in enumerate(o): r[i] = n
        return r
    if len(xs) < 5:
        return float("nan")
    a, b = rk(xs), rk(ys); ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return num / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    root = a[0]
    min_up = int(a[a.index("--min-upload") + 1]) if "--min-upload" in a else 16
    k = float(a[a.index("--k") + 1]) if "--k" in a else 5.0
    win = a[a.index("--window") + 1] if "--window" in a else "d7"
    up = {r["upload_no"]: r for r in csv.DictReader(open(fr_paths.at(root).cat("uploads.csv"), encoding="utf-8"))}
    tags = {r["upload_no"]: r for r in csv.DictReader(open(fr_paths.at(root).cat("upload_tags.csv"), encoding="utf-8"))}
    cr = craft(root)
    rows = []
    for no, t in tags.items():
        u = up.get(no)
        if not u or not u[f"{win}_views"] or int(no) < min_up:
            continue
        rows.append({"no": int(no), "title": u["title"], "logv": math.log10(int(u[f"{win}_views"]) + 1),
                     "hook": float(u["rel_first_q"]) if u["rel_first_q"] else None,
                     "topic_type": t["topic_type"], "subject": t["subject"], "part": t["part"],
                     "title_form": title_form(u["title"])})
        wpm, ans, pay = cr.get(u["video_id"], [None, None, None])
        rows[-1].update(wpm=wpm, pace=bins(wpm, (225, 245), ("slow", "mid", "fast")),
                        answer=bins(ans, (5.01, 10.01), ("<=5s", "5-10s", ">10s")),
                        payoff=bins(pay, (10.01, 20.01), ("<=10s", "10-20s", ">20s")))
    if not rows:
        sys.exit("No training rows.")
    med = st.median(r["logv"] for r in rows)
    hooks = [r["hook"] for r in rows if r["hook"] is not None]
    hmean = st.mean(hooks)
    out = {"trained_on": f"uploads >= {min_up} with {win} views", "window": win, "n": len(rows), "k": k,
           "overall_median_views": round(10 ** med), "overall_mean_hook": round(hmean, 3), "features": {}}
    print(f"n={len(rows)} uploads (>= #{min_up}), median {win} views {10 ** med:,.0f}, mean hook {hmean:.3f}, k={k}\n")
    pw = [r for r in rows if r["wpm"] is not None]
    ph = [r for r in pw if r["hook"] is not None]
    out["pace_rho"] = {"views": round(rho([r["wpm"] for r in pw], [r["logv"] for r in pw]), 2), "n_views": len(pw),
                       "hook": round(rho([r["wpm"] for r in ph], [r["hook"] for r in ph]), 2), "n_hook": len(ph)}
    print(f"pace (wpm_speech_span) Spearman rho: vs {win} views {out['pace_rho']['views']:+.2f} (n={len(pw)}), "
          f"vs first-quarter hook {out['pace_rho']['hook']:+.2f} (n={len(ph)})\n")
    for feat in ("topic_type", "subject", "title_form", "part", "pace", "answer", "payoff"):
        print(f"{feat:<11} {'value':<15} {'n':>2} {"med "+win:>8} {'views x':>7} {'hook +/-':>8}  uploads")
        out["features"][feat] = {}
        groups = {}
        for r in rows:
            groups.setdefault(r[feat], []).append(r)
        for val, g in sorted(groups.items(), key=lambda kv: -st.median(x["logv"] for x in kv[1])):
            w = len(g) / (len(g) + k)
            gm = st.median(x["logv"] for x in g)
            gh = [x["hook"] for x in g if x["hook"] is not None]
            lift = 10 ** (w * (gm - med))
            hd = w * (st.mean(gh) - hmean) if gh else 0.0
            out["features"][feat][val] = {"n": len(g), "median_views": round(10 ** gm), "views_lift": round(lift, 3),
                                          "hook_delta": round(hd, 3), "uploads": sorted(x["no"] for x in g)}
            print(f"{'':<11} {val:<15} {len(g):>2} {10 ** gm:>8,.0f} {lift:>7.2f} {hd:>+8.3f}  {sorted(x['no'] for x in g)}")
        print()
    path = fr_paths.at(root).file("topic_lifts")
    json.dump(out, open(path, "w"), indent=1)
    print("Wrote", path)


if __name__ == "__main__":
    main()
