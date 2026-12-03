#!/usr/bin/env python3
"""Usage: score_ideas.py ROOT [--top 10]
Scoring step of the idea engine (deterministic, no LLM). Reads quotes.csv (supply), the latest
demand snapshot, own/competitor titles + own scripts (novelty), assets/scenes/clips (footage).
Writes WORK/pipeline/02_ideas/ideas.csv and WORK/pipeline/02_ideas/briefs/<idea_id>.md for the top N.
Weights: WORK/pipeline/02_ideas/weights.json."""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import argparse, csv, functools, glob, json, math, os, re, sys, unicodedata
from collections import Counter, defaultdict

ap = argparse.ArgumentParser()
ap.add_argument('root'); ap.add_argument('--top', type=int, default=10)
ap.add_argument('--no-embed', action='store_true', help='skip semantic novelty (keyword only)')
A = ap.parse_args()
R = A.root.rstrip('/')
P = fr_paths.at(R)
IDEAS = P.module('ideas')

def rcsv(p):
    if not p or not os.path.exists(p): return []
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))

def latest(prefix):
    fs = sorted(glob.glob(os.path.join(P.demand, prefix + '_*.csv')))
    return fs[-1] if fs else None

def fnum(x, d=0.0):
    try: return float(x)
    except Exception: return d

DEF = {"mode": "sum", "weights": {"supply": .3, "demand": .25, "footage": .2, "novelty": .15, "source_strength": .1},
       "supply_floor": -1.0, "supply_cap": 10.0, "merge_bonus_per_extra_quote": 0.4, "no_stakes_min_score": 5.0,
       "min_words": 12, "max_idea_words": 150, "merge_gap": 2, "max_merge": 3,
       "demand_floor_topic": "Araki / author", "demand_floor_factor": 0.6, "ignore_demand_topics": ["Stand (general)"],
       "exclude_channels": ["DFDaily"], "footage_shot_cap": 1000, "footage_asset_cap": 150, "footage_shot_share": 0.7,
       "novelty_keywords": 8, "brief_max_words": 400,
       "embed": {"enabled": True, "model": "BAAI/bge-small-en-v1.5", "combine": "min", "floor": 0.55, "ceil": 0.9, "quote_words": 80, "chunk_words": 90},
       "translation_strength": {"Official": 1.0, "Fan": 0.7, "Not established": 0.5, "Original": 0.0},
       "speaker_strength": {"labelled": 1.0, "quoted": 0.8, "dash": 0.8, "essay": 0.6}}
W = dict(DEF)
wp = os.path.join(IDEAS, 'weights.json')
if os.path.exists(wp): W.update({k: v for k, v in json.load(open(wp)).items() if not k.startswith('_')})

# ---------------------------------------------------------------- text helpers
CH = json.load(open(os.path.join(IDEAS, 'characters.json')))
SERIES = {k.lower(): v for k, v in CH['series'].items()}           # 'steel ball run' -> 'Part 7'
CHAR_PART = {k: v[0] for k, v in CH['characters'].items()}
STOP = set("""the and for are but not you your was were this that with have has had from they them their there what when
which who whom how why where its it's his her she him our out can could would should will just than then too very into onto about
over under also been being some any all one two more most such only own same other another each both few those these here
did does doing done get got gets make made like really actually think know said say says told tell going went come came want
wanted look looked see saw much many lot lots thing things way ways even still well yes yeah oh
""".split())
GENERIC = set("jojo jojos bizarre adventure araki hirohiko manga series chapter part shorts short jjba story character characters".split())
def fold(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()

@functools.lru_cache(maxsize=None)
def toks(text):
    t = fold(text).replace('’', "'")
    extra = []
    for m in re.finditer(r'part\s*(\d)', t): extra.append('part' + m.group(1))
    for name, part in SERIES.items():
        if re.search(r'(?<![a-z])' + re.escape(fold(name)) + r'(?![a-z])', t) and part.startswith('Part '):
            extra.append('part' + part.split()[1])
    if re.search(r'(?<![a-z])sbr(?![a-z])', t): extra.append('part7')
    out = []
    for w in re.findall(r"[a-z0-9]+", t):
        if w in STOP or len(w) < 3 and not w.isdigit(): continue
        if len(w) > 4 and w.endswith('s') and not w.endswith('ss'): w = w[:-1]
        out.append(w)
    return tuple(out + extra)

# ---------------------------------------------------------------- load data
SPLIT = re.compile(r'(?<=[.!?])["”’)]*\s+(?=["“‘(]?[A-Z0-9])')
def sentences(t):
    out = []
    for p in re.split(r'\n+', t):
        out += [s.strip() for s in SPLIT.split(p) if s.strip()]
    return out
def trim_q(t):
    """Drop trailing sentence(s) ending in '?' after a statement: the extractor sometimes glues the next interviewer question onto Araki's answer."""
    ss = sentences(t); k = len(ss)
    while k > 1 and ss[k - 1].endswith('?') and not ss[k - 2].endswith('?'): k -= 1
    if k == len(ss): return t, False
    cut = t.index(ss[k]) if ss[k] in t else len(t)
    return t[:cut].rstrip(), True
Q = rcsv(os.path.join(P.text, 'quotes.csv'))
for q in Q:
    q['_n'] = int(re.search(r'q(\d+)$', q['quote_id']).group(1)) if re.search(r'q(\d+)$', q['quote_id']) else 0
    q['_score'] = fnum(q['score'])
    q['_text'], q['_trim'] = trim_q(q['quote_full']); q['_words'] = len(q['_text'].split())

chan = json.load(open(os.path.join(IDEAS, 'feeds/channels.json')))
EXCL = {c.lower() for c in W['exclude_channels']}
yt_path = latest('yt')
YT = [r for r in rcsv(yt_path)]
def clean_title(t): return re.sub(r'\s*#\w+', '', t or '').strip()
comp_titles = [(clean_title(r['title']), 'competitor ' + r['channel'], fnum(r['views_per_day']))
               for r in YT if r.get('role') == 'competitor' and r['channel'].lower() not in EXCL]
own_titles, seen = [], set()
def add_own(t, who):
    t = clean_title(t)
    if t and t.lower() not in seen: seen.add(t.lower()); own_titles.append((t, who, 0.0))
for r in rcsv(P.file('gogo_map')): add_own(r.get('title'), 'own #%s' % r.get('public_order', '?'))
for r in rcsv(P.cat('projects.csv')): add_own(r.get('title'), 'own #%s' % r.get('upload_no', '?'))
for r in YT:
    if r.get('role') == 'own': add_own(r['title'], 'own (yt)')
scripts = []
sp = P.file('fr_scripts')
if os.path.exists(sp):
    parts = re.split(r'(?m)^\s*(\d+)\.\s+', open(sp, encoding='utf-8', errors='ignore').read())
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1].strip(); first = body.split('\n', 1)[0]
        scripts.append((clean_title(re.sub(r'^\S+\s+[—-]\s+', '', first).replace('Title:', '').strip(' "')), 'own script #%s' % parts[i], body))

# idf over quotes + titles + scripts
docs = [set(toks(q['_text'])) for q in Q] + [set(toks(t[0])) for t in comp_titles + own_titles] + [set(toks(s[2])) for s in scripts]
DF = Counter(w for d in docs for w in d); ND = len(docs)
def idf(w):
    v = math.log((ND + 1) / (DF.get(w, 0) + 1)) + 0.2
    return v * (0.15 if w in GENERIC else 1.0)

# demand topics (DF_Daily-excluded recompute of youtube views/day, same formula as feeds/topics.py)
LEX = json.load(open(os.path.join(IDEAS, 'feeds/topics_lexicon.json')))
TPAT = {}
for cat, names in LEX.items():
    for name, al in names.items():
        TPAT[name] = re.compile(r'(?<![a-z0-9])(' + '|'.join(re.escape(a) for a in sorted(al, key=len, reverse=True)) + r')(?![a-z0-9])', re.I)
dem_rows = rcsv(latest('demand_topics'))
dem_file = os.path.basename(latest('demand_topics') or 'none')
for d in dem_rows:
    pat = TPAT.get(d['topic'])
    if pat is not None and 'youtube' in d.get('sources', ''):
        d['_vpd'] = sum(fnum(r['views_per_day']) for r in YT if r.get('role') == 'competitor' and r['channel'].lower() not in EXCL and pat.search(r['title'] or ''))
    else: d['_vpd'] = fnum(d.get('yt_views_per_day'))
mx = {k: max([math.log1p(fnum(d.get(c))) if k != 'v' else math.log1p(d['_vpd']) for d in dem_rows] + [1e-9])
      for k, c in (('v', ''), ('r', 'reddit_score'), ('n', 'news_count'))}
DEM = {}
for d in dem_rows:
    s = 0.5 * math.log1p(d['_vpd']) / mx['v'] + 0.3 * math.log1p(fnum(d['reddit_score'])) / mx['r'] + 0.2 * math.log1p(fnum(d['news_count'])) / mx['n']
    DEM[d['topic']] = round(100 * s, 1)
DMAX = max(list(DEM.values()) + [1e-9])

# footage
ASSETS = rcsv(P.cat('assets.csv'))
SER_ASSETS = defaultdict(list)
for a in ASSETS:
    if a.get('series') and a.get('kind') in ('video', 'image'): SER_ASSETS[a['series']].append(a)
SHOTS = {}   # asset_id -> (no_count, total)
for f in glob.glob(os.path.join(P.scenes, '*.csv')):
    rows = rcsv(f)
    SHOTS[os.path.basename(f)[:-4]] = (sum(1 for r in rows if r.get('subs') == 'no'), len(rows))
CLIPS = rcsv(P.cat('clips.csv'))
def part_series(p):
    if p == 'Part 7': return 'sbr'
    if p == 'OVA': return 'ova'
    m = re.match(r'Part (\d)$', p)
    return 'p' + m.group(1) if m else None

# ---------------------------------------------------------------- candidates
def uniq(seq):
    o = []
    for x in seq:
        if x and x not in o: o.append(x)
    return o

def spellings(c):
    sp = CH['characters'].get(c)
    return [fold(x) for x in (sp[1] if sp else [c])]
def mentioned(c, tl):
    return any(re.search(r'(?<![a-z])' + re.escape(x) + r'(?![a-z])', tl) for x in spellings(c))
def mentioned_chars(g, text):
    """quotes.csv 'characters' is partly source-level; keep only names actually in the quote text, plus any lexicon names found there."""
    tl = fold(text); lst = uniq(c for q in g for c in q['characters'].split(';'))
    return [c for c in lst if mentioned(c, tl)] + [c for c in CH['characters'] if c not in lst and mentioned(c, tl) and ' ' in c or c not in lst and mentioned(c, tl) and len(c) > 4]

def eligible(q):
    if q['_words'] < W['min_words']: return False
    if q['stakes']: return True
    return q['_score'] >= W['no_stakes_min_score']

def qkeys(q):
    ws = Counter(toks(q['_text']))
    return {w for w, _ in sorted(ws.items(), key=lambda kv: -kv[1] * idf(kv[0]))[:8]}
PLACE_RE = re.compile(r'(?<![a-z])(?:' + '|'.join(re.escape(fold(p.rstrip('*'))) + (r'[a-z]*' if p.endswith('*') else '') for p in
                      json.load(open(os.path.join(IDEAS, 'lexicons.json')))['places']) + r')(?![a-z])')
WORKS = [fold(n) for n in SERIES if not set(toks(n)) <= GENERIC]
FUNC = set('through after before between during within without because while though although whether another around against toward towards across along being having making doing something nothing everything anything someone people reader readers thing things always never really maybe perhaps already usually probably'.split())
PARTTOK = re.compile(r'^part\d$')
def specifics(q):
    """Specific anchors in the quote text: characters, places, work titles, and rare key nouns (no stopwords / generic words / part numbers)."""
    if '_spec' in q: return q['_spec']
    t = q['_text']; tl = fold(t); s = set()
    for c in CH['characters']:
        if mentioned(c, tl): s.add('c:' + c.split()[0].lower())
    s |= {'p:' + m.group(0) for m in PLACE_RE.finditer(tl)}
    s |= {'w:' + n for n in WORKS if re.search(r'(?<![a-z])' + re.escape(n) + r'(?![a-z])', tl)}
    s |= {w for w in toks(t) if len(w) >= 5 and w not in GENERIC and w not in FUNC and not PARTTOK.match(w) and idf(w) >= W['merge_min_idf']}
    q['_spec'] = s; return s
FOLLOW = re.compile(r"^(so|then|and|but|how so|why is that|why's that|is it because|is that|was that|does that|did that|is it|was it|in other words|you mean|what do you mean)\b", re.I)
def followup(a, b):
    """b's question is a follow-up about a's answer."""
    qq = b['question']
    if not qq or len(qq.split()) > 30: return False
    qt = set(toks(qq)) - GENERIC
    return bool(FOLLOW.search(qq)) or bool(re.search(r'\b(that|those|such)\b', ' '.join(qq.split()[:8]), re.I)) or bool(qt & specifics(a))
def link(a, b):
    if b['source_id'] != a['source_id'] or b['_n'] - a['_n'] != 1: return False      # adjacent in the same source
    if (specifics(a) & specifics(b)) - SRC_COMMON[a['source_id']]: return True                                      # shared specific keyword
    return followup(a, b)

by_src = defaultdict(list)
for q in Q: by_src[q['source_id']].append(q)
# anchors present in a large share of one source's quotes are that interview's topic, not a link between two quotes
SRC_COMMON = {}
for sid, qs in by_src.items():
    c = Counter(x for q in qs for x in specifics(q))
    SRC_COMMON[sid] = {x for x, n in c.items() if len(qs) >= 6 and n / len(qs) > W['merge_common_frac']}
groups = []
for sid, qs in by_src.items():
    qs.sort(key=lambda x: x['_n']); cur = []
    for q in qs:
        if not eligible(q): continue
        if cur and q['_n'] - cur[-1]['_n'] <= W['merge_gap'] and len(cur) < W['max_merge'] \
           and sum(x['_words'] for x in cur) + q['_words'] <= W['max_idea_words'] and link(cur[-1], q):
            cur.append(q)
        else:
            if cur: groups.append(cur)
            cur = [q]
    if cur: groups.append(cur)

# ---------------------------------------------------------------- scoring
WEAK = {'work','thing','time','people','kind','idea','sort','bit','part','way','lot','something','nothing','everything','anything','someone','feeling','drawing','writing','reader','chapter','serial','serialization','today','year','month','day','week','moment','case','sense','reason','point','person','people','story','manga','character'}
NP = re.compile(r"\b(?:the|a|an|his|her|their|my|our|its|this|that|these|those|of|for|about|with)\s+((?:[A-Za-z][A-Za-z'’-]+\s+)?[A-Za-z][A-Za-z'’-]+)\b", re.I)
BADEND = re.compile(r'(ly|ed|ing|ous|ful|ive|ish|er|est)$')   # adverbs/verbs/adjectives are poor head nouns
def make_title(sub, text, skip, fallback):
    """Plain working title: '<subject> and <noun phrase>' (best 'the/his/of ...' noun phrase by idf; head noun must look like a noun)."""
    def ok(w):
        t = toks(w)
        return bool(t) and len(w) >= 4 and t[0] not in GENERIC and t[0] not in skip and t[0] not in WEAK and w.lower() not in WEAK and not t[0].startswith('part')
    cnt = Counter(); best = None
    for m in NP.finditer(text):
        ws = m.group(1).split()
        head = ws[-1]
        if not ok(head) or (BADEND.search(head.lower()) and not head.lower().endswith(('er', 'ing')) and True) or head.lower().endswith(('ly', 'ed', 'ous', 'ful', 'ive', 'ish')): continue
        if head.lower().endswith('ing') or head.lower() in ('whenever', 'because', 'however', 'should', 'would', 'could', 'between', 'toward', 'towards', 'within', 'without', 'among', 'during', 'through', 'before', 'after', 'while', 'other', 'rather', 'either', 'neither', 'whole', 'same', 'next', 'first', 'last', 'more', 'most'): continue
        cand = [head] if len(ws) == 1 or not ok(ws[0]) or ws[0].lower().endswith(('ly', 'ed')) else ws
        key = ' '.join(w.lower() if w[0].islower() or w.isupper() is False else w for w in cand)
        v = sum(idf(toks(w)[0]) for w in cand if toks(w)) / (1 + .25 * (len(cand) - 1))
        cnt[key] += 1; v *= 1 + .3 * (cnt[key] - 1)
        if best is None or v > best[0]: best = (v, key)
    # proper-noun phrases (places, magazines, works, events) beat plain noun phrases
    prop = Counter()
    for sent in sentences(text):
        ws = re.findall(r"[A-Za-z\u00c0-\u017f][\w'’\u00c0-\u017f-]*", sent)[1:]
        run = []
        for w in ws + ['']:
            if w and w[0].isupper() and len(w) >= 3 and toks(w) and toks(w)[0] not in STOP: run.append(w)
            else:
                if run and not all((toks(x) and toks(x)[0] in skip) or (toks(x) and toks(x)[0] in GENERIC) or x.lower() in WEAK for x in run):
                    ph = [x for x in run if not (toks(x) and toks(x)[0] in skip) and not (toks(x) and toks(x)[0] in GENERIC)]
                    if ph: prop[re.sub(r"['’]s$", '', ' '.join(ph[:3]))] += 1
                run = []
    if prop:
        pk = max(prop, key=lambda p: (sum(idf(toks(x)[0]) for x in p.split() if toks(x)) * (1 + .3 * (prop[p] - 1)), p))
        key = pk
    else:
        key = best[1] if best else ''
    if sub and key: return 'Araki on %s and %s' % (sub, key)
    if key: return 'Araki on %s' % key
    return 'Araki on %s' % (sub or fallback)

def trans_strength(label):
    for k, v in W['translation_strength'].items():
        if label.startswith(k): return v
    return 0.5

def detect_subject(chars, text):
    if not chars: return ''
    tl = fold(text)
    return max(chars, key=lambda c: (sum(tl.count(x) for x in spellings(c)), -chars.index(c)))

def sim_title(vec, vsum, title):
    tv = {w: idf(w) for w in set(toks(title))}
    ts = sum(tv.values())
    if not tv or not vsum: return 0.0
    shared = sum(min(vec[w], tv[w]) for w in tv if w in vec)
    return min(1.0, shared / math.sqrt(vsum * ts))

def sim_script(vec, body):
    st = set(toks(body)); tot = sum(vec.values())
    return 0.9 * sum(v for w, v in vec.items() if w in st) / tot if tot else 0.0

ideas = []
# topic type (WORK/pipeline/07_analytics/topic_types.md) -> learned lift from own uploads (WORK/pipeline/07_analytics/topic_lifts.json)
TL = W.get('topic_lift', {})
TT_CUES = {k: re.compile(v, re.I) for k, v in TL.get('cues', {}).items()}
LIFTS = {}
_lp = os.path.join(R, TL['file']) if TL.get('file') else P.file('topic_lifts')
if TL.get('enabled') and os.path.exists(_lp):
    LIFTS = {k: v['views_lift'] for k, v in json.load(open(_lp))['features'].get('topic_type', {}).items()
             if v['n'] >= TL.get('min_n', 3)}
for _t, _v in TL.get('priors', {}).items():   # no own uploads yet -> prior from competitor evidence, same strength
    LIFTS.setdefault(_t, _v)

CHECKED = {}   # (idea_id, quote_ids) -> reviewed topic type (topic_check.py queue -> topic_checks.csv)
_cp = os.path.join(IDEAS, 'topic_checks.csv')
if os.path.exists(_cp):
    CHECKED = {(r['idea_id'], r['quote_ids']): r['topic_type'] for r in rcsv(_cp) if r.get('topic_type')}

def topic_type(stakes, text):
    for t in ('ordeal', 'inspiration', 'nitpick'):
        if t in TT_CUES and TT_CUES[t].search(text): return t
    if 'series_explainer' in TT_CUES and TT_CUES['series_explainer'].search(text): return 'series_explainer'
    if 'decision' in stakes: return 'story_decision'
    if 'design_reason' in TT_CUES and TT_CUES['design_reason'].search(text): return 'design_reason'
    return 'other'

def topic_lift(t):
    lo, hi = TL.get('clamp', [0.75, 1.35])
    return round(min(hi, max(lo, LIFTS.get(t, 1.0) ** TL.get('strength', 0.5))), 3)

for g in groups:
    text = '\n'.join(q['_text'] for q in g)
    chars = mentioned_chars(g, text)
    parts = uniq(p for q in g for p in q['parts'].split(';'))
    stakes = uniq(s for q in g for s in q['stakes'].split(';'))
    subj = detect_subject(chars, text)
    kwc = Counter(toks(text))
    ctoks = {w for c in chars[:3] for w in toks(c)}
    top_kw = [w for w, _ in sorted(kwc.items(), key=lambda kv: (-kv[1] * idf(kv[0]), kv[0]))][:W['novelty_keywords']]
    # supply
    s_raw = max(q['_score'] for q in g) + W['merge_bonus_per_extra_quote'] * (len(g) - 1)
    supply = min(1.0, max(0.0, (s_raw - W['supply_floor']) / (W['supply_cap'] - W['supply_floor'])))
    # demand
    hay = fold(text + ' ' + ' '.join(parts) + ' ' + ' '.join(chars))
    matched = {n: DEM[n] for n, p in TPAT.items() if n in DEM and n not in W['ignore_demand_topics'] and p.search(hay)}
    best_topic = max(matched, key=matched.get) if matched else ''
    d_best = matched.get(best_topic, 0.0)
    floor = DEM.get(W['demand_floor_topic'], 0.0) * W['demand_floor_factor']
    demand = max(d_best, floor) / DMAX
    # footage
    sers = uniq(part_series(p) for p in parts)
    if not sers:
        sers = uniq(part_series(CHAR_PART.get(c, '')) for c in chars)
    assets = [a for s in sers for a in SER_ASSETS.get(s, [])]
    no_shots = sum(SHOTS.get(a['asset_id'], (0, 0))[0] for a in assets)
    nclip = sum(1 for c in CLIPS if (set(chars) & set(filter(None, (c.get('characters') or '').split(';')))) or c.get('part') in parts)
    footage = 0.0
    if assets or nclip:
        footage = W['footage_shot_share'] * min(1, math.log1p(no_shots) / math.log1p(W['footage_shot_cap'])) \
                  + (1 - W['footage_shot_share']) * min(1, math.log1p(len(assets)) / math.log1p(W['footage_asset_cap']))
        footage = min(1.0, footage + 0.1 * min(1, nclip / 5))
    # novelty
    vec = {w: idf(w) * (1.5 if w in ctoks else 1.0) for w in set(top_kw) | ctoks | {w for w in kwc if w.startswith('part') and w[4:].isdigit()}}
    vsum = sum(vec.values())
    best = (0.0, '', '')
    for t, who, _ in own_titles + comp_titles:
        s = sim_title(vec, vsum, t)
        if s > best[0]: best = (s, t, who)
    for t, who, body in scripts:
        s = max(sim_script(vec, body), sim_title(vec, vsum, t))
        if s > best[0]: best = (s, t or body[:60], who)
    novelty = 1 - best[0]
    # title guess: main subject + key noun/event phrase from the quote
    sub = subj or (parts[0] if parts else '')
    title = make_title(sub, text, set(toks(sub)) | set(toks(' '.join(chars))), g[0]['title'])
    ts = min(trans_strength(q['translation']) for q in g)
    sp = min(W['speaker_strength'].get(q['parse_mode'], 0.5) for q in g) if all(q['speaker'] for q in g) else 0.0
    strength = 0.5 * ts + 0.5 * sp
    ttype, tsrc = topic_type(stakes, text), 'cue'
    _key = ('idea_%s_q%03d' % (g[0]['source_id'], g[0]['_n']), ';'.join(q['quote_id'] for q in g))
    if _key in CHECKED:
        ttype, tsrc = CHECKED[_key], 'checked'
    ideas.append(dict(idea_id='idea_%s_q%03d' % (g[0]['source_id'], g[0]['_n']), title_guess=title,
                      quote_ids=';'.join(q['quote_id'] for q in g), source_ids=';'.join(uniq(q['source_id'] for q in g)),
                      parts=';'.join(parts), characters=';'.join(chars), stakes=';'.join(stakes),
                      supply=round(supply, 3), demand=round(demand, 3), footage=round(footage, 3), novelty=round(novelty, 3),
                      source_strength=round(strength, 3),
                      closest_existing='%s (%s, sim %.2f)' % (best[1], best[2], best[0]) if best[1] else '',
                      topic_type=ttype, topic_src=tsrc, topic_lift=topic_lift(ttype),
                      total=0.0, _g=g, _best_topic=best_topic, _sers=sers, _no=no_shots, _na=len(assets), _kw=top_kw))

# ---------------------------------------------------------------- semantic novelty (embeddings), then totals
EMB = W.get('embed', {})
def idea_text(i):
    g = i['_g']; q = max(g, key=lambda x: x['_score'])
    return (i['title_guess'] + '. ' + ' '.join(q['_text'].split()[:EMB.get('quote_words', 80)])).strip()
if EMB.get('enabled') and not A.no_embed:
    from embed_sim import Embedder
    E = Embedder(os.path.join(IDEAS, 'cache'), EMB['model'])
    refs = [(t, who) for t, who, _ in own_titles + comp_titles]
    cw = EMB.get('chunk_words', 90)
    for t, who, body in scripts:
        ws = body.split()
        for k in range(0, max(1, len(ws) - cw // 2), cw // 2): refs.append((' '.join(ws[k:k + cw]), who))
    RV = E.embed([r[0] for r in refs])
    IV = E.embed([idea_text(i) for i in ideas]); E.save()
    SIM = IV @ RV.T
    lo, hi = EMB['floor'], EMB['ceil']
    for n, i in enumerate(ideas):
        j = int(SIM[n].argmax()); raw = float(SIM[n, j])
        es = min(1.0, max(0.0, (raw - lo) / (hi - lo)))
        i['novelty_kw'] = i['novelty']; i['novelty_emb'] = round(1 - es, 3); i['emb_cos'] = round(raw, 3)
        i['emb_closest'] = '%s (%s, cos %.2f)' % (refs[j][0][:70], refs[j][1], raw)
        if EMB.get('combine', 'min') == 'min': i['novelty'] = round(min(i['novelty'], 1 - es), 3)
        elif es > 1 - i['novelty']: i['novelty'] = round(1 - es, 3)
        if 1 - es < i['novelty_kw']:
            i['closest_existing'] = i['emb_closest'] + ' [semantic]'
# time-aware competitor-premise check (competitors.py: transcripts + videos.csv age / outlier ratio)
CP = W.get('competitor_premise', {})
for i in ideas: i['premise'], i['premise_by'], i['premise_cos'], i['premise_mult'] = '', '', '', 1.0
if CP.get('enabled') and EMB.get('enabled') and not A.no_embed:
    import competitors
    CD = P.cat('competitors')
    vmeta = competitors.meta(CD)
    crefs = competitors.chunks(CD, CP.get('chunk_words', 60), CP.get('step_words', 30))
    if crefs:
        CV = E.embed([c[0] for c in crefs])
        QV = E.embed([' '.join(max(i['_g'], key=lambda x: x['_score'])['_text'].split()[:EMB.get('quote_words', 80)]) for i in ideas]); E.save()
        vids, VM = competitors.per_video_max(QV @ CV.T, crefs)
        thr, fresh, out_r = CP.get('near', 0.85), CP.get('fresh_days', 30), CP.get('outlier_ratio', 3.0)
        for n, i in enumerate(ideas):
            hits = sorted(((float(VM[v][n]), v) for v in vids if VM[v][n] >= thr), reverse=True)
            if not hits: continue
            def label(c, v):
                m = vmeta.get(v, {})
                return '%s %s "%s" %sd x%s' % (m.get('channel', '?'), v, (m.get('title') or '')[:45], m.get('age_days', '?'),
                                               ('%.1f' % m['ratio']) if m.get('ratio') is not None else '?')
            young = [(c, v) for c, v in hits if (vmeta.get(v, {}).get('age_days') or 0) < fresh]
            oldout = [(c, v) for c, v in hits if (vmeta.get(v, {}).get('age_days') or 0) >= fresh and (vmeta.get(v, {}).get('ratio') or 0) >= out_r]
            if young:   # still being pushed by the algorithm
                c, v = young[0]; i['premise'] = 'fresh'; i['premise_mult'] = CP.get('fresh_multiplier', 0.5)
            elif oldout:   # proven demand, old enough to retell
                c, v = oldout[0]; i['premise'] = 'old_winner'
                i['premise_mult'] = min(CP.get('old_winner_cap', 1.15), CP.get('old_winner_multiplier', 1.15))
            else:
                c, v = hits[0]; i['premise'] = 'old'
            i['premise_by'] = label(c, v); i['premise_cos'] = round(c, 3)
# used-quote registry (catalog/uploads.csv quote_ids, set with WORK/pipeline/07_analytics/used_quotes.py)
UQ = W.get('used_quotes', {})
USED = {}   # quote_id -> upload label
for r in rcsv(P.cat('uploads.csv')):
    for qid in (r.get('quote_ids') or '').split(';'):
        if re.match(r'^[A-Z]\w*-q\d+$', qid.strip()):
            USED[qid.strip()] = 'own #%s' % (r.get('upload_no') or r.get('video_id'))
USED_N = defaultdict(list)   # source_id -> [(quote number, label)]
for qid, who in USED.items():
    src, n = qid.rsplit('-q', 1); USED_N[src].append((int(n), who))

def used_flag(i):
    """'used' if the idea quotes a registered quote; 'same_story' if it sits within `window` quotes of one."""
    qs = i['quote_ids'].split(';')
    hit = [USED[q] for q in qs if q in USED]
    if hit: return 'used', hit[0]
    for q in qs:
        src, n = q.rsplit('-q', 1)
        near = [who for m, who in USED_N.get(src, []) if abs(m - int(n)) <= UQ.get('window', 4)]
        if near: return 'same_story', near[0]
    return '', ''

for i in ideas:
    i['used'], i['used_by'] = used_flag(i) if UQ.get('enabled', True) else ('', '')
    comp = {'supply': i['supply'], 'demand': i['demand'], 'footage': i['footage'], 'novelty': i['novelty'], 'source_strength': i['source_strength']}
    ws = W['weights']; wsum = sum(ws.values())
    if W['mode'] == 'product':
        total = 100 * math.exp(sum(ws[k] * math.log(0.05 + comp[k]) for k in ws) / wsum)
    else:
        total = 100 * sum(ws[k] * comp[k] for k in ws) / wsum
    if i['novelty'] < W['novelty_penalty']['below']: total *= W['novelty_penalty']['multiplier']
    total *= i['topic_lift']
    if i['used'] == 'used': total *= UQ.get('used_multiplier', 0.0)
    elif i['used'] == 'same_story': total *= UQ.get('same_story_multiplier', 0.5)
    total *= i['premise_mult']
    i['total'] = round(total, 2)
ideas.sort(key=lambda i: (-i['total'], i['idea_id']))
PIN = set(W.get('pinned_quotes', []))
for i in ideas: i['pinned'] = '1' if PIN & set(i['quote_ids'].split(';')) else ''
COLS = ['idea_id', 'title_guess', 'quote_ids', 'source_ids', 'parts', 'characters', 'stakes', 'supply', 'demand', 'footage',
        'novelty', 'novelty_kw', 'novelty_emb', 'emb_cos', 'source_strength', 'topic_type', 'topic_src', 'topic_lift',
        'used', 'used_by', 'premise', 'premise_by', 'premise_cos', 'premise_mult', 'pinned', 'closest_existing', 'total']
with open(os.path.join(IDEAS, 'ideas.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, COLS, extrasaction='ignore'); w.writeheader(); w.writerows(ideas)

# ---------------------------------------------------------------- briefs
def spec(s):
    return len(re.findall(r'\d', s)) * .3 + sum(1 for i, w in enumerate(s.split()) if i and re.match(r'[A-Z][a-z]{2,}', w)) * .5 + (1 if '"' in s or '“' in s else 0)
def facts(g, n):
    c = []
    for qi, q in enumerate(g):
        for si, s in enumerate(sentences(q['_text'])):
            wc = len(s.split())
            if 6 <= wc <= 30 and s in q['_text'] and not s.endswith('?'): c.append((spec(s) + min(wc, 20) / 20, qi, si, s))
    pick = sorted(c, key=lambda x: -x[0])[:n]
    return [s for _, _, _, s in sorted(pick, key=lambda x: (x[1], x[2]))]
def trunc(s, n):
    w = s.split(); return s if len(w) <= n else ' '.join(w[:n]) + ' ...'
def short_label(l):
    for k, v in (('Official', 'Official/publisher English or licensed translation'), ('Fan', 'Fan/unofficial translation (verify before quoting)'),
                 ('Not established', 'Translation status not established (verify)'), ('Original', 'Original language, no translation')):
        if l.startswith(k): return v
    return l

def brief(i, nfacts):
    g = i['_g']
    L = ['# %s: %s' % (i['idea_id'], i['title_guess']),
        'total %.1f | supply %.2f demand %.2f footage %.2f novelty %.2f | topic %s x%.2f | parts: %s | chars: %s' % (
            i['total'], i['supply'], i['demand'], i['footage'], i['novelty'], i['topic_type'], i['topic_lift'],
            i['parts'] or '-', i['characters'].replace(';', ', ') or '-'), '',
        '## Source (speaker: Araki)']
    for q in g:
        L.append('- %s, %s [%s, %s]; %s' % (q['title'], q['date'], q['source_id'], q['quote_id'], short_label(q['translation']) + ('; trailing interviewer question trimmed' if q['_trim'] else '')))
        if q['question']: L.append('- Interviewer asked: "%s"' % trunc(q['question'], 35))
        L.append('> ' + q['_text'].replace('\n', '\n> '))
    fs = facts(g, nfacts)
    L += ['', '## Verified facts (verbatim)'] + ['- "%s"' % f for f in fs]
    L += ['', '## Demand evidence (%s)' % (i['_best_topic'] or 'general Araki interest')]
    pat = TPAT.get(i['_best_topic']) if i['_best_topic'] else None
    ev = sorted([t for t in comp_titles if (pat.search(t[0]) if pat else re.search(r'araki', t[0], re.I))], key=lambda t: -t[2])[:3]
    L += ['- %s: "%s" (%d views/day)' % (w.replace('competitor ', ''), t, v) for t, w, v in ev] or ['- no matching competitor title in snapshot']
    L += ['', '## Closest existing', '- ' + (i['closest_existing'] or 'none found')]
    if i['premise']:
        L.append('- competitor premise %s (cos %.2f): %s' % (i['premise'], i['premise_cos'], i['premise_by']))
    if i['topic_type'] == 'series_explainer':
        L.append('- format: whole-series explainer; still tell it through this source (proof note or panel on screen)')
    L += ['', '## Footage (subtitle-free shots, subs=no)']
    cand = sorted([(SHOTS[a['asset_id']], a) for s in i['_sers'] for a in SER_ASSETS.get(s, []) if a['asset_id'] in SHOTS and SHOTS[a['asset_id']][0] > 0],
                  key=lambda x: -x[0][0])[:4]
    L += ['- %s (%s): %d of %d shots subs=no' % (a['asset_id'], a['series'], n, t) for (n, t), a in cand]
    L.append('- series %s: %d assets, %d subs=no shots total (no per-character tags; clips.csv %s)' % (
        '/'.join(i['_sers']) or 'none', i['_na'], i['_no'], 'has rows' if CLIPS else 'empty'))
    return '\n'.join(L) + '\n', len(fs)

made, skipped = [], 0
per_src, per_part = Counter(), Counter()
capped = 0
for i in ideas:
    if len(made) >= A.top and not i['pinned']: continue
    sids = i['source_ids'].split(';'); pp = (i['parts'].split(';')[0] if i['parts'] else '')
    if not i['pinned'] and (any(per_src[x] >= W['max_per_source'] for x in sids) or (pp and per_part[pp] >= W['max_per_part'])):
        capped += 1; continue
    for n in (6, 5, 4, 3):
        txt, k = brief(i, n)
        if len(txt.split()) <= W['brief_max_words']: break
    else:
        if not i['pinned']: skipped += 1; continue   # pinned: keep the shortest version even if over the cap
    if k < 1: skipped += 1; continue
    open(os.path.join(IDEAS, 'briefs', i['idea_id'] + '.md'), 'w', encoding='utf-8').write(txt)
    made.append(i)
    for x in sids: per_src[x] += 1
    if pp: per_part[pp] += 1

print('scored %d candidates from %d quotes (demand: %s, yt: %s); briefs %d, skipped %d too long, %d passed over by caps' % (
    len(ideas), len(Q), dem_file, os.path.basename(yt_path or 'none'), len(made), skipped, capped))
for i in made:
    print('%s · %.1f · %s · %s · nov %.2f' % (i['idea_id'], i['total'], i['title_guess'], i['closest_existing'][:80], i['novelty']))
