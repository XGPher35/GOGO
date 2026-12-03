#!/usr/bin/env python3
"""
comp_catalog.py - competitor idea catalog for Fermi Requiem (zero AI tokens; plain Python + yt-dlp)

WHAT IT DOES
  fetch : picks ~25-40 lore/Araki/behind-the-scenes competitor channels (writes the editable list
          analytics/comp_channels.json the first time; afterwards that file is the source of truth),
          pulls each channel's FULL Shorts list (yt-dlp --flat-playlist: id,title,views), then looks up
          upload dates for videos >=100K views (resumable cache analytics/comp_dates_cache.csv,
          1.5-3 s sleep, 2 min back-off on HTTP 429).  Output: analytics/comp_catalog.csv
  match : for every row >=100K views: fact/lore/Araki vs edit/meme/fight keyword classification,
          keyword extraction, top-3 candidate quote_ids from library/text/quotes.csv, own-overlap check
          (our uploads.csv quote_ids/titles + ALL_FR_SCRIPTS.txt), timing bucket.
          Output: ideas/comp_idea_catalog.csv (sorted by views) + ideas/comp_idea_catalog.md (top 60)
  all   : fetch then match

USAGE (run from anywhere)
  /home/arjit/.venvs/jjfad/bin/python tools/comp_catalog.py fetch [--refresh-lists] [--only NAME]
  /home/arjit/.venvs/jjfad/bin/python tools/comp_catalog.py match
  Edit analytics/comp_channels.json (add/remove {"name","handle"|"channel_id"}) to change coverage.

RUNTIME
  channel lists: ~40 channels x 3-10 s = a few minutes (first run), date lookups: ~2.3 s per NEW video
  >=100K (cached forever; first run is ~1-2 h, weekly refresh only looks up new ones, minutes).
  match: seconds.  Safe to Ctrl-C and rerun (resumable).  View counts from yt-dlp flat lists are
  rounded (3 sig. figs); fine for ranking.

WEEKLY REFRESH (not installed; suggestion only)
  cron:  0 6 * * 1  cd '/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30' && /home/arjit/.venvs/jjfad/bin/python tools/comp_catalog.py all >> analytics/comp_catalog.log 2>&1
"""
import csv, json, os, re, subprocess, sys, time, math, random, collections, datetime

W = '/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30'
RADAR = '/mnt/d/$JJFAD/WORK/radar/data'
CH_JSON = f'{W}/analytics/comp_channels.json'
RAW = f'{W}/analytics/comp_raw_shorts.csv'        # every short of every channel (id,channel,title,views)
DATES = f'{W}/analytics/comp_dates_cache.csv'     # video_id,upload_date,status
CATALOG = f'{W}/analytics/comp_catalog.csv'
OUT_CSV = f'{W}/ideas/comp_idea_catalog.csv'
OUT_MD = f'{W}/ideas/comp_idea_catalog.md'
MIN_VIEWS = 100_000
TODAY = datetime.date.today()

MUST = {  # roster the creator asked for: name -> handle (or channel_id)
    'Vítor': {'channel_id': 'UCvEEyB8I_qr56DnSCm7UFHg'},
    'xForts': {'handle': '@xForts'},
    'Yosha': {'channel_id': 'UCzvvjpOBdMxkixLvQOu7ZAw'},
    'Danzi': {'channel_id': 'UC7bewVUZAzeSvlGYR5VkBnw'},
    'Josuke Channel': {'handle': '@JosukeChannel'},
    'NoSchoolSaturdays': {'channel_id': 'UCaShuMPHOyLX4SQ8Y5ija3g'},
    'Rival Rias': {'handle': '@RivalRias'},
    'Rawly': {'handle': '@Rawly445'},
    'PRIREX': {'channel_id': 'UClXuB2mGFVT99mcBZOQbkAA'},
    'lordmechadylan': {'handle': '@lordmechadylan'},
}

FACT_RE = re.compile(r"\b(araki|said|says|why|did you know|based on|planned|almost|real reason|never|inspir\w*|"
                     r"designed?|cut|removed|wanted|originally|revealed?|confirm\w*|explain\w*|admit\w*|secret|"
                     r"behind the scenes|fun fact|hidden|detail|reference|because|truth|actually|origin|"
                     r"cried|hated|regret\w*|mistake|meaning|how|reason|interview|editor|author|created?|"
                     r"drew|draw\w*|lore|history|banned|censor\w*|foreshadow\w*|name|named)\b", re.I)
EDIT_RE = re.compile(r"\b(edit|amv|vs|versus|meme|memes|fight|fights|tier list|ranking|ranked|dub|cosplay|fanart|"
                     r"fan art|pov|skit|parody|funny|reaction|react|shitpost|moments|compilation|music|remix|"
                     r"phonk|animation|speedpaint|speed paint|vine|clip|trend|power scal\w*|who wins|"
                     r"strongest|top \d+|cover|ost)\b", re.I)
STOP = set("""a an the and or but if of to in on at by for with from as is are was were be been being it its this that
these those he she they them his her their you your we our i me my not no so than then too very can could would should
will just also into out up down over about after before when while who what which where how why did do does done have
has had get got make made one all any some more most other each both only own same such here there once than via vs
new old first last part part1 episode ep season anime manga jojo jojos jjba bizarre adventure shorts short youtube
araki hirohiko says said say saying real really truth fact facts did know didn didnt dont doesnt isnt wasnt don t s
like even still every never ever always yes thing things way back time times people person guy man hates hate loved love
actually literally basically simply instead because reason secret hidden insane crazy wild weird most best worst top
character characters story series work works wrote write written draw drew drawn drawing show""".split())

CHARS = set(stem(w) if False else w for w in '''jotaro joseph jonathan dio josuke giorno jolyne johnny gyro kira bucciarati polnareff kakyoin
pucci diavolo valentine speedwagon avdol iggy dobby abbacchio mista narancia fugo trish jougo joestar zeppeli brando
kujo higashikata kars wamuu esidisi cars kishibe rohan koichi okuyasu hol horse star platinum made heaven silver chariot
magician red hierophant green anubis stone free killer queen golden experience cream hermit purple tusk dirty deeds
requiem king crimson doppio weather report dire diego ball run stardust crusaders phantom blood battle tendency
diamond unbreakable wind ocean part parts jojolion lion'''.split())
CHARS_STEMMED = None

# ---------------------------------------------------------------- helpers
def jload(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default

def clean_title(t):
    t = re.sub(r'#\w+', ' ', t or '')
    return re.sub(r'\s+', ' ', t).strip()

def toks(s):
    s = (s or '').lower()
    s = re.sub(r"[’']s\b", '', s)
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", s)]

def stem(w):
    for suf in ('ing', 'ers', 'er', 'ed', 'es', 's'):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)]
    return w

def kw(s):
    return [stem(w) for w in toks(s) if w not in STOP]

def is_char(w):
    global CHARS_STEMMED
    if CHARS_STEMMED is None:
        CHARS_STEMMED = {stem(c) for c in CHARS} | CHARS
    return w in CHARS_STEMMED

def sleep_polite():
    time.sleep(random.uniform(1.5, 3.0))

def ytdlp(args, timeout=240):
    return subprocess.run(['yt-dlp', '--no-warnings'] + args, capture_output=True, text=True, timeout=timeout)

# ---------------------------------------------------------------- channel selection
def pick_channels():
    chans = jload(f'{RADAR}/viral_channels.json', {})
    rows = list(csv.DictReader(open(f'{RADAR}/viral_latest.csv', encoding='utf-8')))
    by = collections.defaultdict(list)
    for r in rows:
        by[r['channel_id']].append(r)
    FACT_TYPES = {'did_you_know', 'author_said', 'author_anecdote', 'when_asked', 'explainer', 'differences',
                  'theory', 'question_hook'}
    out = [dict(name=n, **v, why='must-include roster') for n, v in MUST.items()]
    have_ids = {v.get('channel_id') for v in MUST.values()}
    have_h = {v.get('handle', '').lower() for v in MUST.values()}
    cand = []
    for cid, xs in by.items():
        meta = chans.get(cid, {})
        if cid in have_ids or (meta.get('handle') or '').lower() in have_h:
            continue
        if xs[0]['channel'] == 'Fermi Requiem':
            continue
        fact = sum(1 for x in xs if x['type_primary'] in FACT_TYPES or
                   (FACT_RE.search(clean_title(x['title'])) and not EDIT_RE.search(clean_title(x['title']))))
        edit = sum(1 for x in xs if x['type_primary'] in ('edit_meme', 'fanart', 'cosplay', 'clip_dub', 'pov_skit'))
        share = fact / len(xs)
        med = meta.get('median') or 0
        js = meta.get('jojo_share') or 0
        tot = sum(int(x['views'] or 0) for x in xs)
        araki_t = sum(1 for x in xs if re.search(r'araki', x['title'], re.I))
        known = meta.get('jojo_share') is not None
        big_fact = sum(1 for x in xs if int(x['views'] or 0) >= 300_000 and re.search(r'araki|did you know|real reason|based on|inspired|planned|originally|almost|fun fact|behind the scenes|why', x['title'], re.I) and not EDIT_RE.search(x['title']))
        if big_fact >= 1:
            fact = max(fact, big_fact); share = max(share, 0.25); tot = max(tot, 300_000); js = max(js, 0.5); med = max(med, 5000)
            known = True
        if known and not (fact >= 1 and share >= 0.1 and js >= 0.4 and (med >= 5000 or tot >= 300_000)):
            continue
        if not known and not ((fact >= 2 or araki_t >= 1) and (tot >= 300_000 or araki_t >= 2)):
            continue
        if edit / len(xs) < 0.7:
            cand.append((fact * share * math.log10(max(med, 1000)), cid, xs[0]['channel'], meta.get('handle'), med, js, fact, len(xs)))
    cand.sort(reverse=True)
    for sc, cid, name, handle, med, js, fact, n in cand[:26]:
        e = {'name': name, 'channel_id': cid,
             'why': f'median={med} jojo_share={js} fact_titles={fact}/{n}'}
        if handle:
            e['handle'] = handle
        out.append(e)
    return out

def chan_url(c):
    if c.get('handle'):
        return f"https://www.youtube.com/{c['handle']}/shorts"
    return f"https://www.youtube.com/channel/{c['channel_id']}/shorts"

# ---------------------------------------------------------------- fetch
def read_csv(p):
    return list(csv.DictReader(open(p, encoding='utf-8'))) if os.path.exists(p) else []

def fetch_lists(only=None):
    chans = jload(CH_JSON)
    if chans is None or '--refresh-lists' in sys.argv:
        chans = pick_channels()
        json.dump(chans, open(CH_JSON, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print(f'wrote {CH_JSON} ({len(chans)} channels) - edit it to change coverage')
    raw = {}
    for r in read_csv(RAW):
        raw[r['video_id']] = r
    for c in chans:
        if only and only.lower() not in c['name'].lower():
            continue
        if c.get('skip'):
            continue
        url = chan_url(c)
        ok = False
        for attempt in range(3):
            try:
                p = ytdlp(['--flat-playlist', '--print', '%(id)s\t%(title)s\t%(view_count)s', url])
            except subprocess.TimeoutExpired:
                p = None
            if p and p.stdout.strip():
                n = 0
                for line in p.stdout.splitlines():
                    parts = line.split('\t')
                    if len(parts) < 3 or len(parts[0]) != 11:
                        continue
                    raw[parts[0]] = {'video_id': parts[0], 'channel': c['name'], 'title': parts[1],
                                     'views': parts[2] if parts[2] not in ('NA', 'None') else '0'}
                    n += 1
                print(f"{c['name']}: {n} shorts", flush=True)
                ok = True
                break
            err = (p.stderr if p else 'timeout')
            if '429' in err:
                print('429 - sleeping 120 s', flush=True); time.sleep(120)
            else:
                break
        if not ok:
            print(f"FAILED list: {c['name']} ({url})", flush=True)
        sleep_polite()
        write_raw(raw)
    write_raw(raw)
    return raw

JOJO_RE = re.compile(r"jojo|jjba|araki|\bdio\b|jotaro|josuke|giorno|jolyne|johnny|gyro|kira|bucciarati|polnareff|kakyoin|"
                     r"joseph|jonathan|speedwagon|pucci|diavolo|valentine|stand|hamon|steel ball|stone ocean|golden wind|"
                     r"stardust|diamond is unbreakable|phantom blood|battle tendency|jojolion|star platinum|za warudo|zeppeli", re.I)

def jojo_only_names():
    return {c['name'] for c in (jload(CH_JSON) or []) if c.get('jojo_only')}

JOJO_CHANNELS = {'Josuke Channel', 'xForts', 'Vítor', 'Rival Rias', 'Hamon Beat', 'Danzi', 'Yosha', 'Gyro Zeppeli loves pizza mozzarella', 'COMIZ', 'Johnny Joãoestrela', 'Jojodoss', 'lordmechadylan', 'War Land'}

def keep_row(r, jo=None):
    jo = jojo_only_names() if jo is None else jo
    return r['channel'] not in jo or bool(JOJO_RE.search(r['title'] or ''))

def write_raw(raw):
    with open(RAW, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['video_id', 'channel', 'title', 'views'])
        w.writeheader()
        w.writerows(raw.values())

def known_dates():
    d = {}
    for r in read_csv(DATES):
        if r.get('upload_date'):
            d[r['video_id']] = r['upload_date']
    for r in read_csv(f'{W}/analytics/competitor_dates_2026-12-03.csv'):
        if r.get('published') and r['video_id'] not in d:
            d[r['video_id']] = r['published']
    for r in read_csv(f'{RADAR}/viral_latest.csv'):
        if r.get('published') and r['video_id'] not in d:
            d[r['video_id']] = r['published']
    return d

def fill_dates(raw):
    d = known_dates()
    failed = {r['video_id'] for r in read_csv(DATES) if not r.get('upload_date')}
    jo = jojo_only_names()
    todo = [r for r in raw.values() if keep_row(r, jo) and int(r['views'] or 0) >= MIN_VIEWS and r['video_id'] not in d
            and (r['video_id'] not in failed or '--retry' in sys.argv)]
    if '--all-classes' not in sys.argv:  # dates only matter for fact rows; edits/memes/'other' stay undated (use --all-classes to date everything)
        todo = [r for r in todo if classify(r['title']) == 'fact']
    todo.sort(key=lambda r: -int(r['views'] or 0))
    print(f'{len(todo)} dates to look up (>= {MIN_VIEWS} views)', flush=True)
    new = not os.path.exists(DATES)
    f = open(DATES, 'a', newline='', encoding='utf-8'); w = csv.writer(f)
    if new:
        w.writerow(['video_id', 'upload_date', 'status'])
    fails = 0
    for i, r in enumerate(todo, 1):
        try:
            p = ytdlp(['--skip-download', '--print', '%(upload_date)s',
                       f"https://www.youtube.com/shorts/{r['video_id']}"], timeout=90)
            out = (p.stdout.strip().splitlines() or [''])[-1]
            if p.returncode == 0 and len(out) == 8 and out.isdigit():
                w.writerow([r['video_id'], f'{out[:4]}-{out[4:6]}-{out[6:]}', 'ok']); fails = 0
            else:
                err = ((p.stderr or '').strip().splitlines() or ['?'])[-1]
                if '429' in err or 'Too Many' in err:
                    print('429 - sleeping 120 s', flush=True); f.flush(); time.sleep(120)
                    fails += 1
                else:
                    w.writerow([r['video_id'], '', 'err:' + err[:80]]); fails += 1
        except subprocess.TimeoutExpired:
            w.writerow([r['video_id'], '', 'timeout']); fails += 1
        f.flush()
        if i % 50 == 0:
            print(f'{i}/{len(todo)}', flush=True)
        if fails >= 15:
            print('15 consecutive failures - stopping (partial saved; rerun to resume)', flush=True)
            break
        sleep_polite()
    f.close()

def write_catalog(raw):
    d = known_dates()
    rows = []
    jo = jojo_only_names()
    for r in raw.values():
        if not keep_row(r, jo):
            continue
        v = int(r['views'] or 0)
        ud = d.get(r['video_id'], '')
        age = vpd = ''
        if ud:
            age = max((TODAY - datetime.date.fromisoformat(ud)).days, 1)
            vpd = round(v / age)
        rows.append({'video_id': r['video_id'], 'channel': r['channel'], 'title': r['title'], 'views': v,
                     'upload_date': ud, 'age_days': age, 'views_per_day': vpd,
                     'url': f"https://www.youtube.com/shorts/{r['video_id']}"})
    rows.sort(key=lambda x: -x['views'])
    with open(CATALOG, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    big = [r for r in rows if r['views'] >= MIN_VIEWS]
    print(f'catalog: {len(rows)} shorts, {len(big)} >=100K, {sum(1 for r in big if r["upload_date"])} dated -> {CATALOG}')

def cmd_fetch():
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    raw = fetch_lists(only)
    fill_dates(raw)
    write_catalog(raw)

# ---------------------------------------------------------------- match
def classify(title):
    t = clean_title(title)
    f = len(FACT_RE.findall(t)); e = len(EDIT_RE.findall(t))
    strong = bool(re.search(r'\baraki\b|did you know|real reason|based on|inspired|planned|originally|almost|'
                            r'fun fact|behind the scenes|cut from|removed|wanted to|never', t, re.I))
    if f and (strong or f > e) and not (e and not strong and e >= f):
        return 'fact'
    if e:
        return 'edit/meme/fight'
    return 'other' if not f else 'fact'

def bucket(age):
    if age == '' or age is None:
        return 'unknown'
    age = int(age)
    return '0-14d' if age <= 14 else '15-60d' if age <= 60 else '2-12mo' if age <= 365 else 'older'

def load_quotes():
    qs = read_csv('/mnt/d/$JJFAD/library/text/quotes.csv')
    docs = []
    for q in qs:
        text = ' '.join([q['title'], q['quote_full'] or q['quote'], q.get('topics') or '', q.get('characters') or ''])
        docs.append((q, set(kw(text))))
    df = collections.Counter()
    for _, s in docs:
        df.update(s)
    N = len(docs)
    idf = {w: math.log((N + 1) / (c + 0.5)) for w, c in df.items()}
    return docs, idf

def load_own():
    ups = read_csv('/mnt/d/$JJFAD/catalog/uploads.csv')
    used = {}
    for u in ups:
        for qid in (u.get('quote_ids') or '').replace(';', ',').split(','):
            qid = qid.strip()
            if qid:
                used.setdefault(qid, u['title'])
    own_docs = [(f"upload: {u['title']}", set(kw(u['title']))) for u in ups]
    txt = open('/mnt/d/$JJFAD/WORK/ALL_FR_SCRIPTS.txt', encoding='utf-8').read()
    parts = re.split(r'\n(?=\d+\. )', txt)
    for p in parts:
        m = re.match(r'(\d+)\. ', p)
        if m and len(p) > 100:
            own_docs.append((f'script #{m.group(1)}: ' + p[:60].replace('\n', ' '), set(kw(p))))
    return used, own_docs

def cmd_match():
    cat = read_csv(CATALOG)
    docs, idf = load_quotes()
    used, own_docs = load_own()
    idf_default = max(idf.values())
    out = []
    for r in cat:
        v = int(r['views'] or 0)
        if v < MIN_VIEWS:
            continue
        cls = classify(r['title'])
        keys = list(dict.fromkeys(kw(clean_title(r['title']))))
        keys_rare = sorted(keys, key=lambda w: -idf.get(w, idf_default))
        cands = []
        if keys:
            for q, s in docs:
                hit = [w for w in keys if w in s]
                if len(hit) < 1:
                    continue
                sc = sum(idf.get(w, 0) for w in hit)
                cands.append((sc, len(hit), q, hit))
            cands.sort(key=lambda x: (-x[0], -x[1]))
        # candidate = at least 2 shared keywords, or 1 very rare one
        good = [c for c in cands if sum(1 for w in c[3] if not is_char(w)) >= 2 and c[0] >= 9][:3]
        qids = ';'.join(c[2]['quote_id'] for c in good)
        snippets = ' || '.join(f"{c[2]['quote_id']}[{','.join(c[3])}]: " +
                               (c[2]['quote_full'] or c[2]['quote'])[:110].replace('\n', ' ') for c in good)
        best = round(good[0][0], 1) if good else 0
        # own overlap
        own = []
        for qid in qids.split(';'):
            if qid in used:
                own.append(f'quote used in "{used[qid]}"')
        top = {w for w in keys_rare if not is_char(w)}
        top = set(sorted(top, key=lambda w: -idf.get(w, idf_default))[:4])
        for label, s in own_docs:
            if len(top & s) >= 2 and sum(idf.get(w, idf_default) for w in top & s) >= 9:
                own.append(label)
        out.append({'video_id': r['video_id'], 'channel': r['channel'], 'title': r['title'], 'views': v,
                    'upload_date': r['upload_date'], 'age_days': r['age_days'], 'views_per_day': r['views_per_day'],
                    'timing': bucket(r['age_days']), 'jojo_title': 'yes' if (JOJO_RE.search(r['title']) or r['channel'] in JOJO_CHANNELS) else 'no', 'class': cls, 'keywords': ' '.join(keys_rare[:6]),
                    'candidate_quote_ids': qids, 'quote_score': best,
                    'quote_snippets': snippets, 'has_quote': 'yes' if good else 'no',
                    'own_overlap': 'yes' if own else 'no', 'own_overlap_detail': ' | '.join(dict.fromkeys(own))[:200],
                    'url': r['url']})
    out.sort(key=lambda x: -x['views'])
    with open(OUT_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    top = out[:60]
    with open(OUT_MD, 'w', encoding='utf-8') as f:
        f.write(f'# Competitor idea catalog - top 60 of {len(out)} Shorts >=100K views\n\n')
        f.write('Generated by tools/comp_catalog.py match. Full table: comp_idea_catalog.csv\n\n')
        f.write('| # | Views | Posted | Channel | Title | Class | Quote? | Candidate quote_ids | Own overlap |\n|---|---|---|---|---|---|---|---|---|\n')
        for i, x in enumerate(top, 1):
            f.write(f"| {i} | {x['views']:,} | {x['upload_date'] or '?'} ({x['timing']}) | {x['channel']} | "
                    f"[{clean_title(x['title']).replace('|', '/')}]({x['url']}) | {x['class']} | {x['has_quote']} | "
                    f"{x['candidate_quote_ids'] or '-'} | {x['own_overlap']} |\n")
    c = collections.Counter(x['class'] for x in out)
    print(f'{len(out)} rows >=100K: {dict(c)}; with quote: {sum(x["has_quote"]=="yes" for x in out)}; '
          f'no own overlap & fact & quote: {sum(x["class"]=="fact" and x["has_quote"]=="yes" and x["own_overlap"]=="no" for x in out)}')
    print(f'-> {OUT_CSV}\n-> {OUT_MD}')

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'fetch':
        cmd_fetch()
    elif cmd == 'match':
        cmd_match()
    elif cmd == 'all':
        cmd_fetch(); cmd_match()
    else:
        print(__doc__)
