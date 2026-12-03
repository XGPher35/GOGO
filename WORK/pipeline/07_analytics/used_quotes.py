#!/usr/bin/env python3
"""Used-quote registry: which quotes.csv IDs each upload used (catalog/uploads.csv `quote_ids`). No LLM calls.

  used_quotes.py ROOT suggest [--video ID ...] [--top 3]   rank quotes against each upload's script (embeddings)
  used_quotes.py ROOT set VIDEO_ID 'A055-q021;A055-q022'    write quote_ids (use '-' for "no quote: lore/meta")

Scripts come from WORK/ALL_FR_SCRIPTS.txt (paths.json fr_scripts): the newest block that names the video ID
(caption refreshes), else the numbered body in the first section (upload_no). Suggestions are a starting point:
confirm them by reading, then `set`. score_ideas.py excludes registered quotes and penalises their neighbours.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, os, re, sys


def scripts_by_video(P):
    txt = open(P.file('fr_scripts'), encoding='utf-8', errors='ignore').read()
    proj = {r['upload_no']: r['video_id'] for r in csv.DictReader(open(P.cat('projects.csv'), encoding='utf-8')) if r['video_id']}
    paras = [p.strip() for p in re.split(r'\n\s*\n', txt) if p.strip()]
    out = {}
    # first section: "N. Title\n<body>" blocks before the first "===" header
    first = txt.split('\n===', 1)[0]
    for m in re.finditer(r'(?m)^(\d+)\.\s+[^\n]*\n\s*([^\n]{150,})', first):
        vid = proj.get(m.group(1))
        if vid:
            out[vid] = m.group(2).strip()
    # later sections: a paragraph naming the ID, then the next long paragraph is the transcript
    for i, p in enumerate(paras):
        for vid in set(re.findall(r'(?:\(|shorts/)([\w-]{11})\)?', p)):
            own = [l for l in p.split('\n')[1:] if len(l.split()) >= 40]
            body = own[0] if own else next((q for q in paras[i + 1:i + 4] if len(q.split()) >= 40 and not q.startswith('http')), None)
            if body:
                out[vid] = body
    return out


def load_uploads(P):
    path = P.cat('uploads.csv')
    rows = list(csv.DictReader(open(path, encoding='utf-8')))
    return path, rows


def save_uploads(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, restval='')
        w.writeheader(); w.writerows(rows)


def suggest(P, vids, top):
    sys.path.insert(0, P.module('ideas'))
    from embed_sim import Embedder
    import numpy as np
    S = scripts_by_video(P)
    Q = list(csv.DictReader(open(os.path.join(P.text, 'quotes.csv'), encoding='utf-8')))
    E = Embedder(os.path.join(P.module('ideas'), 'cache'))
    QV = E.embed([' '.join(q['quote'].split()[:80]) for q in Q])
    _, rows = load_uploads(P)
    for r in rows:
        vid = r['video_id']
        if vids and vid not in vids:
            continue
        body = S.get(vid)
        if not body:
            print(f"{r['upload_no'] or '?':>3} {vid} no script found | {r['title'][:50]}"); continue
        ws = body.split()
        chunks = [' '.join(ws[k:k + 90]) for k in range(0, max(1, len(ws) - 45), 45)]
        sim = (E.embed(chunks) @ QV.T).max(axis=0)
        best = np.argsort(-sim)[:top]
        print(f"{r['upload_no'] or '?':>3} {vid} {r['title'][:55]} | now: {r.get('quote_ids', '')}")
        for j in best:
            print(f"      {sim[j]:.3f} {Q[j]['quote_id']:<14} {' '.join(Q[j]['quote'].split()[:22])}")
    E.save()


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    P = fr_paths.at(a[0])
    if a[1] == 'suggest':
        vids = set(a[a.index('--video') + 1:]) if '--video' in a else set()
        vids = {v for v in vids if not v.startswith('--')}
        top = int(a[a.index('--top') + 1]) if '--top' in a else 3
        return suggest(P, vids, top)
    if a[1] == 'set' and len(a) >= 4:
        path, rows = load_uploads(P)
        hit = [r for r in rows if r['video_id'] == a[2]]
        if not hit:
            sys.exit('video not in uploads.csv: ' + a[2])
        hit[0]['quote_ids'] = a[3]
        save_uploads(path, rows)
        return print(f"{a[2]} quote_ids = {a[3]}")
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
