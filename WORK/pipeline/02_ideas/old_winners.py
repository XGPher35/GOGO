#!/usr/bin/env python3
"""old_winners.py ROOT -> pipeline/02_ideas/old_winners.csv

Competitor outlier Shorts (views >= outlier_ratio x channel median, age >= fresh_days; thresholds from
weights.json competitor_premise) whose transcript premise matches one of our quotes (cos >= near), so we have
a first-hand source to retell it from. Up to 3 quotes per video. Videos without a transcript can't be matched
(counted in the summary line). No LLM. Shown by `fr ideas`.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import competitors
from embed_sim import Embedder


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    P = fr_paths.at(sys.argv[1]); D = P.module('ideas')
    W = json.load(open(os.path.join(D, 'weights.json'), encoding='utf-8'))
    CP, EMB = W.get('competitor_premise', {}), W.get('embed', {})
    thr, fresh, out_r = CP.get('near', 0.85), CP.get('fresh_days', 30), CP.get('outlier_ratio', 3.0)
    CD = P.cat('competitors'); vmeta = competitors.meta(CD)
    wins = {v for v, m in vmeta.items() if (m['age_days'] or 0) >= fresh and (m['ratio'] or 0) >= out_r}
    refs = [c for c in competitors.chunks(CD, CP.get('chunk_words', 60), CP.get('step_words', 30)) if c[1] in wins]
    have = {v for _, v in refs}
    Q = [q for q in csv.DictReader(open(os.path.join(P.text, 'quotes.csv'), encoding='utf-8'))
         if q['speaker'] and len(q['quote'].split()) >= W.get('min_words', 12)]
    ideas = {}
    ip = os.path.join(D, 'ideas.csv')
    if os.path.exists(ip):
        for n, r in enumerate(csv.DictReader(open(ip, encoding='utf-8')), 1):
            for qid in r['quote_ids'].split(';'): ideas.setdefault(qid, (r['idea_id'], n))
    rows = []
    if refs:
        E = Embedder(os.path.join(D, 'cache'), EMB['model'])
        CV = E.embed([c[0] for c in refs])
        QV = E.embed([' '.join(q['quote'].split()[:EMB.get('quote_words', 80)]) for q in Q]); E.save()
        vids, VM = competitors.per_video_max(QV @ CV.T, refs)
        for v in vids:
            col = VM[v]; top = col.argsort()[::-1][:3]
            m = vmeta[v]
            for j in top:
                if col[j] < thr: break
                q = Q[j]; idea, rank = ideas.get(q['quote_id'], ('', ''))
                rows.append(dict(channel=m['channel'], video_id=v, title=m['title'], age_days=m['age_days'],
                                 views=int(m['views'] or 0), outlier_ratio=round(m['ratio'], 2), quote_id=q['quote_id'],
                                 cos=round(float(col[j]), 3), idea_id=idea, idea_rank=rank, source=q['title'][:60],
                                 quote=' '.join(q['quote'].split()[:30])))
    rows.sort(key=lambda r: (-r['outlier_ratio'], r['video_id'], -r['cos']))
    cols = ['channel', 'video_id', 'title', 'age_days', 'views', 'outlier_ratio', 'quote_id', 'cos', 'idea_id', 'idea_rank', 'source', 'quote']
    with open(os.path.join(D, 'old_winners.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    print('old winners: %d outliers >= %dd (x%.0f), %d with transcripts, %d matched -> %d rows in old_winners.csv'
          % (len(wins), fresh, out_r, len(have), len({r['video_id'] for r in rows}), len(rows)))


if __name__ == '__main__':
    main()
