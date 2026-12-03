"""Competitor Shorts metadata + transcript chunks, shared by score_ideas.py (premise check) and old_winners.py.

meta(CD)   -> {video_id: dict(channel, title, upload_date, age_days, views, ratio)}  (ratio = views / channel median views)
chunks(CD) -> [(text, video_id)] of transcript chunks (catalog/competitors/transcripts + channels/*/transcripts)
"""
import csv, datetime as _dt, glob, os


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def meta(CD, today=None):
    today = today or _dt.date.today()
    out = {}
    for vp in [os.path.join(CD, 'videos.csv')] + glob.glob(os.path.join(CD, 'channels', '*', 'videos.csv')):
        chan = os.path.basename(os.path.dirname(vp)) if os.path.dirname(vp) != CD else None
        for r in csv.DictReader(open(vp, encoding='utf-8')):
            try:
                age = (today - _dt.datetime.strptime(r.get('upload_date', '')[:8], '%Y%m%d').date()).days
            except ValueError:
                age = None
            out[r['video_id']] = dict(channel=r.get('channel') or chan or '?', title=r.get('title', ''),
                                      upload_date=r.get('upload_date', ''), age_days=age, views=_f(r.get('views')),
                                      ratio=_f(r.get('median_ratio') or r.get('ratio_to_median')))
    return out


def chunks(CD, cw=60, st=30):
    out = []
    for tp in sorted(glob.glob(os.path.join(CD, 'transcripts', '*.txt')) + glob.glob(os.path.join(CD, 'channels', '*', 'transcripts', '*.txt'))):
        ws = open(tp, encoding='utf-8').read().split(); vid = os.path.basename(tp)[:-4]
        for k in range(0, max(1, len(ws) - st), st):
            out.append((' '.join(ws[k:k + cw]), vid))
    return out


def per_video_max(S, refs):
    """S: (n_items, n_chunks) cosine matrix -> list of {video_id: max cosine} per item."""
    vids = sorted({v for _, v in refs}); idx = {v: [] for v in vids}
    for j, (_, v) in enumerate(refs): idx[v].append(j)
    return vids, {v: S[:, js].max(1) for v, js in idx.items()}
