#!/usr/bin/env python3
"""brief_v2.py R [--top 10] [--ids ID,ID]  -- upgrade briefs in place (run after score_ideas.py).

Appends to each briefs/<idea_id>.md: claim ledger skeleton, cross-source links,
suggested hook mode, kill-test checklist, 6-beat stub. Idempotent (marker-based).
Stdlib only. Method: WORK/rulebook/script_method.md
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, math, os, re, sys, collections

MARK = "<!-- brief_v2 -->"
MAX_WORDS = 650
QWORDS = ("what", "why", "how", "did", "do", "does", "were", "was", "is", "are", "can", "could", "would",
          "will", "who", "where", "when", "which", "have", "has", "had", "tell", "please", "isn't", "wasn't")
STOP = set("""I The A An And But So Then That This It He She They We You My His Her Their Our If When While As At In On Of
For With Is Was Are Were Be Yes No Well Oh Ah Um Hmm Not Now Maybe Also Even Still Just All Some Many Most Each One
Two Three Four Five There Here What Why How Who Where Which After Before Because Though Although Since Until Perhaps
Actually Basically Honestly Of Course Like Araki JoJo Stand Stands Part Japan Japanese English Jump Manga Chapter
Volume Series Story Mr Mrs Ms Dr
Steel Ball Run Stardust Crusaders Diamond Unbreakable Vento Aureo Golden Wind Phantom Blood Battle Tendency Stone Ocean
Jojolion Lion Ultra Weekly Shonen Shueisha Magazine Monthly Eureka Fanroad Cool Shock Visitor Poker Arms Boy Wicked""".split())
SERIES_OK = set()


def words(s):
    return len(s.split())


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def load(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def src_type(src, q):
    """Return source_type label from ID prefix + sources.csv type."""
    sid = src["source_id"] if src else q["source_id"]
    t = (src or {}).get("type", "")
    p = sid[:1]
    if p == "V":
        return "volume note"
    if p == "M":
        return "chapter comment"
    if p == "J":
        return "JoJonium"
    if p == "S" and "JOJOVELLER" in t:
        return "JOJOVELLER"
    if "afterword" in (t + " " + (src or {}).get("title", "")).lower():
        return "afterword"
    if q.get("question", "").strip():
        return "Q&A"
    if "essay" in t.lower() or "commentary" in t.lower() or "comment" in t.lower():
        return "afterword/commentary"
    return "interview (no question logged)"


def trans_label(t):
    tl = t.lower()
    if "machine" in tl:
        return "machine"
    if tl.startswith("official") or "licensed" in tl[:40]:
        return "official"
    if "fan" in tl or "unofficial" in tl:
        return "fan"
    if tl.startswith("original language"):
        return "original language"
    return "unestablished"


def permission(stype, spk, tl):
    base = "say directly" if (stype == "Q&A" and "araki" in spk.lower()) else "paraphrase with attribution"
    if tl in ("fan", "machine", "unestablished"):
        return f"qualify ({tl} tr.)" + ("; base: direct" if base == "say directly" else "")
    return base


def is_real_question(q):
    q = q.strip()
    if not q:
        return False
    if "?" in q:
        return True
    first = re.sub(r"[^a-z']", " ", q.lower()).split()
    return bool(first) and first[0] in QWORDS


def trunc(s, n):
    w = s.split()
    return s if len(w) <= n else " ".join(w[:n]) + "…"


def yr(d):
    return d[:4] if d and d[:4].isdigit() else ""


def build_index(quotes):
    """doc freq of lowercase tokens; set of tokens that behave like proper nouns."""
    df = collections.Counter()
    capmid = collections.Counter()
    low = collections.Counter()
    toks = {}
    for q in quotes:
        t = q["quote"]
        ws = re.findall(r"[A-Za-z][A-Za-z'’\-]+", t)
        toks[q["quote_id"]] = set()
        for m in re.finditer(r"[A-Za-z][A-Za-z'’\-]+", t):
            w = re.sub(r"['’]s$", "", m.group(0).rstrip("'’-"))
            lw = w.lower()
            pre = t[:m.start()].rstrip()
            sent_start = (not pre) or pre[-1] in ".!?\"“”(—-:"
            if w[0].isupper() and not sent_start:
                capmid[lw] += 1
            elif w[0].islower():
                low[lw] += 1
        for w in set(re.sub(r"['’]s$", "", x.lower()) for x in ws):
            df[w] += 1
    proper = {w for w, c in capmid.items() if c >= 2 and c >= 3 * low.get(w, 0)}
    return df, proper


def terms_of(q, proper):
    t = q["quote"]
    out = set()
    for m in re.finditer(r"[A-Za-z][A-Za-z'’\-]+", t):
        w = re.sub(r"['’]s$", "", m.group(0).rstrip("'’-"))
        if w in STOP or len(w) < 3:
            continue
        if w[0].isupper() and w.lower() in proper:
            out.add(w.lower())
    for c in re.split(r"[;,]", q.get("characters", "")):
        for w in re.findall(r"[A-Za-z]{3,}", c):
            if w not in STOP:
                out.add(w.lower())
    return out


def display_term(w, qtexts):
    for t in qtexts:
        m = re.search(r"\b" + re.escape(w) + r"\b", t, re.I)
        if m:
            return m.group(0)
    return w


def cross_links(idea_qs, all_qs, srcs, df, proper, N, title=""):
    mine = set()
    for q in idea_qs:
        mine |= terms_of(q, proper)
    idf = lambda w: math.log(N / max(1, df.get(w, 1)))
    mine = {w for w in mine if df.get(w, 0) <= 60}
    subject = set()
    for q in idea_qs:
        for c in re.split(r"[;,]", q.get("characters", "")):
            subject |= {w.lower() for w in re.findall(r"[A-Za-z]{3,}", c) if w not in STOP}
    subject |= {w.lower() for w in re.findall(r"[A-Za-z]{3,}", title)
                if w.lower() in proper and w not in STOP and df.get(w.lower(), 0) <= 40}
    mysrc = {q["source_id"] for q in idea_qs}
    mynorm = {norm(q["quote"])[:200] for q in idea_qs}
    mytoks = set(norm(" ".join(q["quote"] for q in idea_qs)).split())
    cands = []
    for q in all_qs:
        if q["source_id"] in mysrc or words(q["quote"]) < 8:
            continue
        sh = terms_of(q, proper) & mine
        if not sh:
            continue
        strong = [w for w in sh if df.get(w, 0) <= 25]
        if not (sh & subject) and len(strong) < 2:
            continue  # single incidental proper noun is not the same subject
        n = norm(q["quote"])
        if n[:200] in mynorm:
            continue
        qt = set(n.split())
        if len(qt & mytoks) / max(1, len(qt)) > 0.85:
            continue  # near-duplicate text
        sc = sum(sorted((idf(w) for w in sh), reverse=True)[:3])
        cands.append((sc, q, sorted(sh, key=lambda w: df.get(w, 0))))
    cands.sort(key=lambda x: (-x[0], x[1]["quote_id"]))
    picked, seen = [], set()
    for sc, q, sh in cands:
        if q["source_id"] in seen:
            continue
        seen.add(q["source_id"])
        picked.append((q, sh))
        if len(picked) == 3:
            break
    return picked


def make(idea, quotes_by_id, all_qs, srcs, df, proper, brief, top_note=""):
    qids = idea["quote_ids"].replace(";", ",").split(",")
    iqs = [quotes_by_id[i] for i in qids if i in quotes_by_id]
    if not iqs:
        return None
    q0 = iqs[0]
    # facts from brief
    m = re.search(r"## Verified facts \(verbatim\)\n(.*?)(?:\n## |\Z)", brief, re.S)
    facts = re.findall(r'^- "(.*)"\s*$', m.group(1), re.M) if m else []
    N = len(all_qs)
    out = [MARK, "", "## Claim ledger (fill support/contradiction)",
           "| # | claim | speaker | source_type | date | transl. | script_permission |", "|--|--|--|--|--|--|--|"]
    cw = 14
    rows = []
    for i, f in enumerate(facts[:6], 1):
        owner = next((q for q in iqs if norm(f)[:60] in norm(q["quote"])), q0)
        s = srcs.get(owner["source_id"])
        st = src_type(s, owner)
        tl = trans_label(owner["translation"])
        d = owner["date"] or (s or {}).get("date", "") or "undated"
        rows.append((i, f, owner["speaker"] or "Araki", st, d, tl, permission(st, owner["speaker"], tl)))

    def ledger(cw, short):
        return [f"| {i} | \"{trunc(f, cw)}\" | {sp} | {st} | {d} | {tl} | {pm.split(' (')[0].split(';')[0] if short else pm} |"
                for i, f, sp, st, d, tl, pm in rows]

    s0 = srcs.get(q0["source_id"])
    st0 = src_type(s0, q0)
    d0 = q0["date"] or (s0 or {}).get("date", "")
    links = cross_links(iqs, all_qs, srcs, df, proper, N, idea.get('title_guess', ''))

    def linkblock(lw):
        L = ["", "## Cross-source links (check before combining: timeline tripwire)"]
        if not links:
            L.append("- none found with a shared specific proper noun in a different source.")
        for q, sh in links:
            s = srcs.get(q["source_id"])
            dd = q["date"] or (s or {}).get("date", "")
            gap = ""
            if yr(dd) and yr(d0):
                g = int(yr(dd)) - int(yr(d0))
                gap = f", {abs(g)} y {'after' if g > 0 else 'before'} main" if g else ", same year"
            names = ", ".join(display_term(w, [q["quote"]] + [x["quote"] for x in iqs]) for w in sh[:3])
            L.append(f"- [{q['quote_id']}] {src_type(s, q)}, {dd or 'undated'}{gap}; shared: {names}. \"{trunc(q['quote'], lw)}\"")
        return L

    # hook mode
    qq = q0["question"].strip()
    if is_real_question(qq):
        mode = "A (documented question)"
        why = f"the source logs a real question: \"{trunc(qq, 22)}\". Verify it in the source before saying \"When Araki was asked\"."
    elif q0["source_id"][:1] == "A" and qq:
        mode = "B (\"asked about\")"
        why = f"interviewer line is a prompt, not a literal question (\"{trunc(qq, 14)}\"); do not quote it as a question."
    elif st0.startswith("interview"):
        mode = "C (afterword or note framing)"
        why = "no interviewer line logged; open the source before using B."
    else:
        mode = "C (afterword or note)"
        lead = {"volume note": "a volume note", "chapter comment": "a chapter comment", "JoJonium": "a JoJonium afterword",
                "JOJOVELLER": "a JOJOVELLER comment"}.get(st0, "an afterword")
        why = f"{st0} has no interview question: \"In {lead}, Araki revealed…\"."
    tail = ["", "## Hook mode", f"- **{mode}**: {why}",
            "", "## Kill tests (any fail on answer/proof/attribution = reject)",
            "- one-sentence: __ | answer: __ | reveal: __",
            "- proof: __ | risk: __",
            f"- novelty: closest = {idea.get('closest_existing') or 'none'}; distinct because __",
            "", "## Beats (<60 s, ~140 words)",
            "1 question: __ / 2 answer: __ / 3 proof: __ / 4 complication: __ / 5 escalation: __ / 6 payoff (no new question): __", ""]
    for cw_, lw, sh_ in ((12, 20, False), (8, 14, True), (6, 10, True), (5, 7, True)):
        txt = "\n".join(out + ledger(cw_, sh_) + linkblock(lw) + tail)
        if words(brief) + words(txt) <= MAX_WORDS:
            break
    return txt


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    R = a[0]
    top = int(a[a.index("--top") + 1]) if "--top" in a else 10
    ids = a[a.index("--ids") + 1].split(",") if "--ids" in a else None
    base = fr_paths.at(R).module("ideas")
    ideas = load(os.path.join(base, "ideas.csv"))
    quotes = load(os.path.join(fr_paths.at(R).text, "quotes.csv"))
    srcs = {r["source_id"]: r for r in load(os.path.join(fr_paths.at(R).text, "sources.csv"))}
    qb = {q["quote_id"]: q for q in quotes}
    df, proper = build_index(quotes)
    bdir = os.path.join(base, "briefs")
    cut = os.path.getmtime(os.path.join(base, "ideas.csv")) - 30
    sel = []
    for it in ideas:
        p = os.path.join(bdir, it["idea_id"] + ".md")
        if not os.path.exists(p):
            continue
        if ids is not None:
            if it["idea_id"] in ids:
                sel.append(it)
        elif os.path.getmtime(p) >= cut and (len(sel) < top or it.get("pinned") == "1"):  # latest score_ideas run; pinned always
            sel.append(it)
    for it in sel:
        p = os.path.join(bdir, it["idea_id"] + ".md")
        brief = open(p, encoding="utf-8").read().split(MARK)[0].rstrip() + "\n"
        add = make(it, qb, quotes, srcs, df, proper, brief)
        if add is None:
            print("skip", it["idea_id"]); continue
        open(p, "w", encoding="utf-8").write(brief + "\n" + add)
        print(it["idea_id"], words(brief) + words(add), "words")


if __name__ == "__main__":
    main()
