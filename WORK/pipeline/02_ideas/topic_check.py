#!/usr/bin/env python3
"""Queue the top idea candidates whose topic type has not been checked yet. Stdlib, no LLM calls.

  topic_check.py ROOT [--top 30]

Writes WORK/pipeline/02_ideas/topic_check_queue.md: one block per unchecked idea (id, cue-based type, question, quote).
A reviewer (an LLM chat pass, or the creator) reads it against WORK/pipeline/07_analytics/topic_types.md and appends rows to
WORK/pipeline/02_ideas/topic_checks.csv: idea_id, quote_ids, topic_type, reason, checked_by.
score_ideas.py uses a checked type instead of the cue-based one when idea_id and quote_ids still match
(merging can change quote_ids; then the row is ignored and the idea is queued again).
Loop: score_ideas.py -> topic_check.py -> review -> score_ideas.py, until the queue is empty.

Extra rule for `ordeal`: the creator (or staff) went through real hardship, danger, illness or a strong personal
ordeal. A small everyday fear or gripe is `other`.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, sys

FIELDS = ["idea_id", "quote_ids", "topic_type", "reason", "checked_by"]


def load_checks(path):
    if not os.path.exists(path):
        return {}
    return {(r["idea_id"], r["quote_ids"]): r for r in csv.DictReader(open(path, encoding="utf-8"))}


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    P = fr_paths.at(a[0])
    top = int(a[a.index("--top") + 1]) if "--top" in a else 30
    ideas_dir = P.module("ideas")
    checks_path = os.path.join(ideas_dir, "topic_checks.csv")
    if not os.path.exists(checks_path):
        with open(checks_path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(FIELDS)
    checks = load_checks(checks_path)
    quotes = {q["quote_id"]: q for q in csv.DictReader(open(os.path.join(P.text, "quotes.csv"), encoding="utf-8"))}
    ideas = list(csv.DictReader(open(os.path.join(ideas_dir, "ideas.csv"), encoding="utf-8")))[:top]
    todo = [i for i in ideas if (i["idea_id"], i["quote_ids"]) not in checks]
    out = [f"# Topic check queue ({len(todo)} of top {top} unchecked)\n",
           "Types: ordeal / story_decision / inspiration / design_reason / nitpick / lore / meta / other. "
           "Rubric: WORK/pipeline/07_analytics/topic_types.md (ordeal = real hardship, not a small fear).\n"]
    for i in todo:
        out.append(f"## {i['idea_id']} | cue type: {i['topic_type']} | quote_ids: {i['quote_ids']}")
        for qid in i["quote_ids"].split(";"):
            q = quotes.get(qid, {})
            if q.get("question"):
                out.append(f"Q: {q['question'][:200]}")
            words = (q.get("quote") or "").split()
            out.append("A: " + " ".join(words[:140]) + (" ..." if len(words) > 140 else ""))
        out.append("")
    with open(os.path.join(ideas_dir, "topic_check_queue.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"{len(todo)} of top {top} unchecked -> WORK/pipeline/02_ideas/topic_check_queue.md")


if __name__ == "__main__":
    main()
