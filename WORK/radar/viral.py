#!/usr/bin/env python3
"""Radar v2: JoJo viral finder. ZERO AI tokens (yt-dlp + YouTube Data API + rules only).
  viral.py run        discover -> scan channels -> dates (API) -> captions -> tag -> CSV + RADAR section
  viral.py scan        same minus discovery (continue channel scans/dates/captions; allowed beside a render)
  viral.py report     re-tag + rewrite CSV/section from the caches only (no network)
Settings: viral_config.json. Caches (resumable): data/viral_channels.json, data/viral_videos.json, data/captions/.
Output: data/viral_<date>.csv, data/viral_latest.csv, data/viral_section.md (also put into Docs/RADAR.md).
"""
import csv, datetime as dt, json, os, random, re, statistics as st, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from radar import ROOT, WORK, DATA, UPLOADS, REPORT, free_gb, rendering, MIN_FREE_GB  # noqa: E402

CFG = json.loads((HERE / 'viral_config.json').read_text())
CAPS = CFG['caps']
CH_F, VID_F, CAP_D = DATA / 'viral_channels.json', DATA / 'viral_videos.json', DATA / 'captions'
LOCK = HERE / 'viral.lock'
YTDLP = os.path.expanduser('~/.local/bin/yt-dlp')
TODAY = dt.date.today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc)
STATS = {'yt_calls': 0, 'api_units': 0, 'new_channels': 0, 'scanned': 0, 'captions_ok': 0, 'captions_fail': 0}


def low_mem(mb=1500):
    """Light steps (flat yt-dlp JSON, caption text) may run beside a render; stop only if RAM is short."""
    try:
        return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) < mb * 1024
    except Exception:
        return False


def log(m):
    print(f"[{dt.datetime.now():%H:%M:%S}] viral: {m}", flush=True)


def load(p, d):
    try:
        return json.loads(p.read_text())
    except Exception:
        return d


def save(p, obj):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False))
    tmp.replace(p)


def nap():
    time.sleep(random.uniform(*CAPS['sleep_s']))


def ytdlp_json(url, extra=()):
    STATS['yt_calls'] += 1
    try:
        p = subprocess.run([YTDLP, '--flat-playlist', '-J', '--no-warnings', *extra, url],
                           capture_output=True, text=True, timeout=90)
        return json.loads(p.stdout) if p.returncode == 0 and p.stdout else None
    except Exception as e:
        log(f"yt-dlp failed {url[:60]}: {e}")
        return None
    finally:
        nap()


# ---------- keywords / tagging ----------
SUBJ = {
    'araki': r'araki|hirohiko', 'part1': r'phantom blood|jonathan|zeppeli\b(?!.*gyro)|speedwagon',
    'part2': r'battle tendency|joseph|caesar|kars|esidisi|wamuu|lisa lisa', 'part3': r'stardust|jotaro|kakyoin|polnareff|avdol|iggy|\bdio\b|za warudo|star platinum',
    'part4': r'diamond is unbreakable|josuke|kira|yoshikage|killer queen|rohan|okuyasu|koichi|morioh|crazy diamond',
    'part5': r'golden wind|vento aureo|giorno|bucciarati|bruno|diavolo|doppio|narancia|mista|abbacchio|fugo|trish|king crimson|gold experience',
    'part6': r'stone ocean|jolyne|pucci|ermes|anasui|weather report|made in heaven|whitesnake|f\.?f\b|foo fighters',
    'part7': r'steel ball run|\bsbr\b|johnny|gyro|valentine|d4c|tusk|diego|hot pants',
    'part8': r'jojolion|gappy|josuke 8|wonder of u|toru|yasuho', 'part9': r'jojolands|jodio',
}
NOT_JOJO = re.compile(r'jojo rabbit|jojo ?siwa|fox searchlight', re.I)
JOJO_KW = re.compile(r'jojo|jjba|araki|\bstand\b|' + '|'.join(SUBJ[k] for k in SUBJ if k != 'araki'), re.I)
# (type, regex). Order = priority for the primary type. Types are FORMAT/ANGLE, not content.
TYPES = [
    ('when_asked', r"when (araki|he|the author|the creator)\b.*\b(was )?asked|araki (was|got) asked|asked araki|araki('s)? (answer|response|reply)|interview"),
    ('author_said', r"araki (said|says|explained|explains|revealed|reveals|admit|confirm|confess|hate|love|like|wanted|regret|almost|made|chose|named|based|drew|draws)|according to araki|araki'?s? (reason|quote|opinion|favorite|favourite|rule)"),
    ('author_anecdote', r"araki('s)? (age|ageless|vampire|life|young|real life|routine|daily|workout|diet|house|editor|assistant)|how araki|why araki|araki (is|was|never|doesn'?t|didn'?t)\b(?! asked)"),
    ('did_you_know', r"did you know|didn'?t know|you (never|probably|might have) (knew|noticed|missed)|fun fact|nobody (knows|noticed|talks)|most (fans|people) (don'?t|didn'?t)|little.known|hidden|easter egg|you missed|secret|detail|not a coincidence|coincidence|\bfacts?\b|never \w+ (correctly|right)"),
    ('vs', r"\bvs\.?\b|versus|\bor\b[^?]*\?|who (would )?win"),
    ('ranking', r"\btop \d+|rank|tier list|every (single )?\w+|all (the )?\w+ (stands|jojos|villains|parts)|\d+ (things|facts|reasons|times|stands)"),
    ('power_scaling', r"strongest|weakest|most powerful|how strong|could \w+ beat|beat(s)? \w+|overpowered|\bop\b|too strong|toughest"),
    ('theory', r"theory|theories|what if|could (it|this)|actually|the truth|real reason|what really|true meaning"),
    ('says_about', r"says (a lot )?about|tells us|what \w+ (says|means)|meaning of|symbol"),
    ('differences', r"difference|anime vs manga|manga vs anime|censor|changed|adaptation|anime only|manga only"),
    ('opinion_talk', r"need to talk about|unpopular opinion|hot take|underrated|overrated|fans are (angry|mad)|fans (really )?(don'?t|hate|want)|is (it )?bad|ruined|falling off"),
    ('question_hook', r"^\s*(why|how|what|who|which|is|does|did|can|could|would|was|are|do|should)\b.*|\?\s*[^\w]*$"),
    ('explainer', r"explained|explain|how does|how do|how did|what is|what are|lore|origin|history of|why (is|does|did|do|was|are)"),
    ('reference', r"reference|inspired by|based on|real.life|irl|in real life"),
    ('clip_dub', r"episode ?\d|\bep\.? ?\d|\bdub\b|different languages|trailer|teaser|opening|ending|scene|enters|\bclip\b|\bpv\b|moments"),
    ('pov_skit', r"\bpov\b|when you|me when|be like|if \w+ (was|were|had)|skit|comic ?dub"),
    ('fanart', r"gender ?swap|rule 63|fan ?art|art style|drawing|drew|animation fan|redraw|manga animation|animated|animatic"),
    ('edit_meme', r"\bedit\b|amv|phonk|4k|meme|lol|funny|moment|average .* (fan|enjoyer)|lowkey|aura|walk|these men|😭|🥀|✌|lofi|remix|but it'?s|\bcover\b|\bx jojo|jojo x|crossover|shoulder|muda|ora ora"),
    ('cosplay', r"cosplay"),
]
TYPES = [(t, re.compile(rx, re.I)) for t, rx in TYPES]
STOP = set('the a an and or of to in on for is are was were this that with his her their your you it its what why how who when does did araki jojo jojos said says about made like just very most more from have has had about bizarre adventure shorts short anime part'.split())


def subjects(text):
    return [k for k, rx in SUBJ.items() if re.search(rx, text, re.I)]


def tag(title, caption):
    """Returns (primary, all_tags, method). Title rules first; caption only adds tags the title lacks."""
    t = re.sub(r'#\S+', ' ', title or '')
    tags, method = [k for k, rx in TYPES if rx.search(t)], 'rule:title'
    if re.search(r'#(comic ?dub|skit|pov)\b', title or '', re.I) and 'pov_skit' not in tags:
        tags.append('pov_skit')
    cap_tags = [k for k, rx in TYPES if k != 'question_hook' and caption and rx.search(caption[:300])]
    extra = [k for k in cap_tags if k not in tags]
    if extra:
        tags += extra
        method = 'rule:title+caption' if len(tags) > len(extra) else 'rule:caption'
    if caption and re.match(r"^\s*(why|how|what|who|which|is|does|did|have you|ever wonder)", caption, re.I) and 'question_hook' not in tags:
        tags.append('question_hook'); method = 'rule:title+caption' if len(tags) > 1 else 'rule:caption'
    return (tags[0] if tags else 'other'), tags, (method if tags else 'rule:none')


def words(s):
    return {w for w in re.findall(r"[a-z0-9']{4,}", (s or '').lower()) if w not in STOP}


# ---------- roster ----------
def roster():
    ids, handles = set(), set()
    try:
        d = json.loads((WORK / 'pipeline/02_ideas/feeds/channels.json').read_text())
        for c in d.get('competitors', []) + d.get('own', []):
            handles.add((c.get('handle') or '').lower()); ids.add(c.get('channel_id'))
    except Exception:
        pass
    try:
        with open(ROOT / 'catalog/competitors/videos.csv', newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                ids.add(r['channel_id']); handles.add(r['channel_handle'].lower())
    except Exception:
        pass
    ids.discard(None); ids.discard(''); handles.discard('')
    return ids, handles


# ---------- steps ----------
def add_channel(chans, cid, name, handle, via):
    if not cid:
        return
    if cid not in chans:
        chans[cid] = {'name': name, 'handle': handle, 'first_seen': TODAY, 'last_scanned': None, 'via': via}
        STATS['new_channels'] += 1
    elif handle and not chans[cid].get('handle'):
        chans[cid]['handle'] = handle


def add_video(vids, vid, **kw):
    v = vids.setdefault(vid, {'first_seen': TODAY})
    for k, val in kw.items():
        if val not in (None, ''):
            if k == 'found_via':
                fv = set(filter(None, v.get('found_via', '').split(';'))) | {val}
                v['found_via'] = ';'.join(sorted(fv))[:200]
            else:
                v[k] = val


def discover(chans, vids):
    n = CAPS['search_results_per_query']
    jobs = [(f"ytsearch{n}:{q} #shorts", f"search:{q}") for q in CFG['yt_queries']]
    jobs += [(f"ytsearchdate{n}:{q} #shorts", f"date:{q}") for q in CFG['date_queries']]
    jobs += [(f"https://www.youtube.com/hashtag/{h}/shorts", f"hashtag:{h}") for h in CFG['hashtag_pages']]
    random.shuffle(jobs)
    for url, via in jobs[:CAPS['max_queries_per_run']]:
        d = ytdlp_json(url, ['--playlist-end', str(n)] if url.startswith('http') else [])
        if not d:
            continue
        k = 0
        for e in d.get('entries') or []:
            dur = e.get('duration')
            if not e.get('id') or (dur and dur > 180):
                continue
            add_video(vids, e['id'], title=e.get('title'), views=e.get('view_count'), channel_id=e.get('channel_id'),
                      duration_s=dur, found_via=via)
            add_channel(chans, e.get('channel_id'), e.get('channel'), e.get('uploader_id'), via)
            k += 1
        log(f"{via}: {k} shorts")


def api():
    sys.path.insert(0, str(WORK / 'pipeline/07_analytics'))
    import yt_api
    return yt_api


def api_search(chans, vids):
    try:
        ya = api()
    except BaseException as e:
        log(f"API unavailable ({e}); skipping API search"); return
    after = (NOW - dt.timedelta(days=CFG['api_search_days'])).strftime('%Y-%m-%dT%H:%M:%SZ')
    for q in CFG['api_search_queries']:
        if STATS['api_units'] + 100 > CAPS['api_max_units_per_run']:
            log('API search: unit cap reached'); break
        try:
            r = ya.get('https://www.googleapis.com/youtube/v3/search', part='snippet', q=q, type='video',
                       videoDuration='short', order='viewCount', publishedAfter=after, maxResults=50)
        except BaseException as e:
            log(f"API search '{q}' failed: {str(e)[:120]}"); break
        STATS['api_units'] += 100
        for it in r.get('items', []):
            s = it['snippet']
            add_video(vids, it['id']['videoId'], title=s['title'], channel_id=s['channelId'], published=s['publishedAt'],
                      found_via=f"api:{q}")
            add_channel(chans, s['channelId'], s['channelTitle'], None, f"api:{q}")
        log(f"API search '{q}': {len(r.get('items', []))}")


def scan_channels(chans, vids, roster_ids):
    cut = (dt.date.today() - dt.timedelta(days=CAPS['rescan_days'])).isoformat()
    todo = [c for c, v in chans.items() if not v.get('last_scanned') or v['last_scanned'] < cut]
    todo.sort(key=lambda c: (chans[c].get('last_scanned') or '', c in roster_ids))  # never-scanned, non-roster first
    for cid in todo[:CAPS['max_channel_scans_per_run']]:
        if low_mem():
            log('low RAM; stopping channel scans'); break
        d = ytdlp_json(f"https://www.youtube.com/channel/{cid}/shorts", ['--playlist-end', str(CAPS['shorts_per_channel'])])
        c = chans[cid]
        c['last_scanned'] = TODAY
        STATS['scanned'] += 1
        if not d:
            c['scan_error'] = TODAY; continue
        ents = [e for e in d.get('entries') or [] if e.get('id')]
        views = [e['view_count'] for e in ents if e.get('view_count') is not None]
        c.update(name=d.get('channel') or c.get('name'), handle=d.get('uploader_id') or c.get('handle'),
                 subs=d.get('channel_follower_count'), n_shorts=len(views),
                 median=st.median(views) if views else None,
                 jojo_share=round(sum(bool(JOJO_KW.search(e.get('title') or '')) for e in ents) / len(ents), 2) if ents else 0)
        c.pop('scan_error', None)
        for e in ents:
            add_video(vids, e['id'], title=e.get('title'), views=e.get('view_count'), channel_id=cid)


def fetch_dates(vids, chans):
    """videos.list (1 unit / 50 ids) for videos that might be breakouts and lack a date or a channel."""
    try:
        ya = api()
    except BaseException as e:
        log(f"API unavailable ({e}); skipping dates"); return
    b = CFG['breakout']
    need = []
    for vid, v in vids.items():
        c = chans.get(v.get('channel_id'), {})
        cand = not v.get('channel_id') or v.get('views') is None or (v.get('views') or 0) >= b['min_views'] and (
            (c.get('median') and v['views'] / c['median'] >= 3) or (c.get('subs') and v['views'] >= 5 * c['subs']))
        if cand and (not v.get('published') or not v.get('channel_id') or v.get('api_on') != TODAY and v.get('api_on', '') < (dt.date.today() - dt.timedelta(days=3)).isoformat()):
            need.append(vid)
    log(f"dates: {len(need)} videos need API details")
    for i in range(0, len(need), 50):
        if STATS['api_units'] + 1 > CAPS['api_max_units_per_run']:
            log('dates: unit cap reached'); break
        ids = need[i:i + 50]
        try:
            r = ya.get('https://www.googleapis.com/youtube/v3/videos', part='snippet,contentDetails,statistics', id=','.join(ids))
        except BaseException as e:
            log(f"videos.list failed: {str(e)[:120]}"); break
        STATS['api_units'] += 1
        for it in r.get('items', []):
            s, cd, sx = it['snippet'], it['contentDetails'], it.get('statistics', {})
            m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', cd.get('duration', ''))
            dur = sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else None
            add_video(vids, it['id'], title=s['title'], channel_id=s['channelId'], published=s['publishedAt'], duration_s=dur,
                      views=int(sx['viewCount']) if 'viewCount' in sx else None, api_on=TODAY)
            add_channel(chans, s['channelId'], s['channelTitle'], None, 'api:videos')
        for vid in ids:
            vids[vid].setdefault('api_on', TODAY)


def score(vids, chans, roster_ids, roster_handles):
    b = CFG['breakout']
    rows = []
    for vid, v in vids.items():
        c = chans.get(v.get('channel_id'))
        if not c or not v.get('views'):
            continue
        title = v.get('title') or ''
        jojo = bool(JOJO_KW.search(title)) or c.get('jojo_share', 0) >= 0.4 or (c.get('jojo_share', 0) >= 0.2 and any(
            x.startswith(('search:', 'date:', 'hashtag:', 'api:')) for x in v.get('found_via', '').split(';') if x))
        if not jojo or NOT_JOJO.search(title) or (v.get('duration_s') and v['duration_s'] > 180):
            continue
        med, subs, views = c.get('median'), c.get('subs'), v['views']
        ratio = views / med if med and (c.get('n_shorts') or 0) >= b['min_channel_shorts'] else None
        vps = views / subs if subs else None
        small = bool(subs is not None and subs < b['small_subs'])
        brk = views >= b['min_views'] and ((ratio or 0) >= b['min_ratio'] or (small and (vps or 0) >= b['small_views_per_sub']))
        age = vpd = None
        if v.get('published'):
            pub = dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))
            age = max((NOW - pub).total_seconds() / 86400, 0.25)
            vpd = views / age
        rows.append(dict(video_id=vid, url=f"https://www.youtube.com/shorts/{vid}", title=title, channel=c.get('name'),
                         channel_id=v['channel_id'], handle=c.get('handle'),
                         on_roster=v['channel_id'] in roster_ids or (c.get('handle') or '').lower() in roster_handles,
                         subs=subs, channel_median=int(med) if med else None, n_shorts=c.get('n_shorts'), views=views,
                         ratio=round(ratio, 1) if ratio else None, views_per_sub=round(vps, 1) if vps else None,
                         published=(v.get('published') or '')[:10], age_days=round(age, 1) if age else None,
                         views_per_day=int(vpd) if vpd else None, duration_s=v.get('duration_s'), breakout=brk,
                         small_channel=small, found_via=v.get('found_via', ''), first_seen=v.get('first_seen')))
    return rows


def fetch_captions(rows):
    CAP_D.mkdir(exist_ok=True)
    todo = [r for r in rows if r['breakout'] and not (CAP_D / f"{r['video_id']}.json").exists()]
    todo.sort(key=lambda r: -(r['ratio'] or r['views_per_sub'] or 0))
    for r in todo[:CAPS['max_caption_fetches_per_run']]:
        if low_mem():
            log('low RAM; stopping captions'); break
        vid, out = r['video_id'], CAP_D / r['video_id']
        STATS['yt_calls'] += 1
        try:
            subprocess.run([YTDLP, '--skip-download', '--write-auto-subs', '--write-subs', '--sub-langs', 'en.*,en',
                            '--sub-format', 'json3', '--no-warnings', '-o', str(out), f"https://www.youtube.com/watch?v={vid}"],
                           capture_output=True, text=True, timeout=90)
        except Exception as e:
            log(f"captions {vid}: {e}")
        files = sorted(CAP_D.glob(f"{vid}*.json3"))
        text, status = '', 'none'
        if files:
            try:
                ev = json.loads(files[0].read_text()).get('events', [])
                text = ' '.join(''.join(s.get('utf8', '') for s in e.get('segs', [])) for e in ev
                                if e.get('tStartMs', 0) < 15000 and e.get('segs')).replace('\n', ' ')
                text, status = re.sub(r'\s+', ' ', text).strip(), 'ok'
            except Exception:
                status = 'parse_error'
            for f in files:
                f.unlink()
        STATS['captions_ok' if status == 'ok' else 'captions_fail'] += 1
        (CAP_D / f"{vid}.json").write_text(json.dumps({'text': text, 'status': status, 'at': TODAY}))
        nap()


def own_titles():
    try:
        with open(UPLOADS, newline='', encoding='utf-8') as f:
            return [r['title'] for r in csv.DictReader(f)]
    except Exception:
        return []


def finish(rows):
    own = [(t, words(t)) for t in own_titles()]
    for r in rows:
        cp = load(CAP_D / f"{r['video_id']}.json", {})
        cap = cp.get('text', '')
        r['caption_status'] = cp.get('status', 'not_fetched')
        r['first_caption'] = cap[:160]
        r['type_primary'], tags, r['type_method'] = tag(r['title'], cap)
        r['type_tags'] = ';'.join(tags)
        r['subjects'] = ';'.join(subjects(r['title'] + ' ' + cap))
        w = words(r['title'])
        hit = next((t for t, ow in own if len(w & ow) >= 2), '')
        r['own_overlap'] = hit[:60]
    rows.sort(key=lambda r: (not r['breakout'], -(r['ratio'] or 0), -(r['views_per_sub'] or 0)))
    cols = ['video_id', 'channel', 'handle', 'channel_id', 'on_roster', 'subs', 'channel_median', 'n_shorts', 'views', 'ratio',
            'views_per_sub', 'published', 'age_days', 'views_per_day', 'duration_s', 'breakout', 'small_channel', 'type_primary',
            'type_tags', 'type_method', 'subjects', 'first_caption', 'caption_status', 'own_overlap', 'title', 'url', 'found_via', 'first_seen']
    for p in (DATA / f'viral_{TODAY}.csv', DATA / 'viral_latest.csv'):
        with open(p, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    return rows


def md_title(r, n=55):
    return f"[{r['title'][:n].replace('|', '/').replace('[', '(').replace(']', ')')}]({r['url']})"


def section(rows, chans, roster_ids, roster_handles):
    B = [r for r in rows if r['breakout']]
    bc = CFG['breakout']
    new_ch = [c for c, v in chans.items() if c not in roster_ids and (v.get('handle') or '').lower() not in roster_handles]
    L = ['<!-- viral:start -->', '## 5. Viral finder (radar v2)', '',
         f"Breakout = views >= {bc['min_views']:,} and (>= {bc['min_ratio']}x the channel's median Short, or channel < {bc['small_subs']//1000}K subs "
         f"with views >= {bc['small_views_per_sub']}x subs). Types are tagged by rules (title + first 15 s of captions), no AI.", '',
         f"Channels known: {len(chans)} ({len(new_ch)} not on the old roster). Videos scored: {len(rows)}. Breakouts: {len(B)}.", '']
    wk = [r for r in B if r['age_days'] is not None and r['age_days'] <= 7]
    label = 'last 7 days'
    if len(wk) < 5:
        wk, label = [r for r in B if r['age_days'] is not None and r['age_days'] <= 30], 'last 30 days (fewer than 5 this week)'
    L += [f"### Breakouts this week ({label}, top 15)", '', '| x | v/sub | type | channel (subs) | title | views | age |', '|--:|--:|--|--|--|--:|--:|']
    for r in sorted(wk, key=lambda r: -((r['ratio'] or 0) + (r['views_per_sub'] or 0) / 2))[:15]:
        L.append(f"| {r['ratio'] or '-'} | {r['views_per_sub'] or '-'} | {r['type_primary']} | {(r['channel'] or '')[:18]} ({(r['subs'] or 0)/1000:.0f}K) | "
                 f"{md_title(r)} | {r['views']:,} | {r['age_days']:.0f}d |")
    L += ['', '### Proven types, last 90 days', '', '| type | breakouts | median x | examples |', '|--|--:|--:|--|']
    by = {}
    for r in B:
        if r['age_days'] is not None and r['age_days'] <= 90:
            for t in r['type_tags'].split(';') if r['type_tags'] else ['other']:
                by.setdefault(t, []).append(r)
    for t, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        xs = [r['ratio'] for r in rs if r['ratio']]
        ex = ' '.join(f"[{i+1}]({r['url']})" for i, r in enumerate(sorted(rs, key=lambda r: -(r['ratio'] or 0))[:3]))
        L.append(f"| {t} | {len(rs)} | {st.median(xs):.1f} | {ex} |" if xs else f"| {t} | {len(rs)} | - | {ex} |")
    ow = CFG['old_winner']
    old = [r for r in B if r['age_days'] and ow['min_age_days'] <= r['age_days'] <= ow['max_age_days']
           and (r['ratio'] or 0) >= ow['min_ratio'] and not r['own_overlap']]
    L += ['', f"### Old winners we haven't done ({ow['min_age_days']}-{ow['max_age_days']} days old, >= {ow['min_ratio']}x, no title overlap with our uploads)", '',
          '| x | type | subject | title | views | age |', '|--:|--|--|--|--:|--:|']
    for r in sorted(old, key=lambda r: -r['ratio'])[:15]:
        L.append(f"| {r['ratio']} | {r['type_primary']} | {r['subjects'] or '-'} | {md_title(r)} | {r['views']:,} | {r['age_days']:.0f}d |")
    if STATS['yt_calls'] or STATS['api_units']:
        (DATA / 'viral_laststats.json').write_text(json.dumps({**STATS, 'date': TODAY}))
    ls = load(DATA / 'viral_laststats.json', STATS)
    L += ['', f"Full table: WORK/radar/data/viral_latest.csv. Last network run ({ls.get('date', TODAY)}): {ls['yt_calls']} yt-dlp calls, {ls['api_units']} API units, "
          f"{ls['new_channels']} new channels, {ls['scanned']} channels scanned, captions {ls['captions_ok']} ok / {ls['captions_fail']} none.",
          '<!-- viral:end -->']
    txt = '\n'.join(L) + '\n'
    (DATA / 'viral_section.md').write_text(txt, encoding='utf-8')
    if REPORT.exists():
        cur = REPORT.read_text(encoding='utf-8')
        cur = re.sub(r'<!-- viral:start -->.*?<!-- viral:end -->\n?', '', cur, flags=re.S)
        REPORT.write_text(cur.rstrip('\n') + '\n\n' + txt, encoding='utf-8')
    return len(B), len(new_ch)


def main():
    a = sys.argv[1] if len(sys.argv) > 1 else ''
    if a not in ('run', 'scan', 'report'):
        sys.exit(__doc__)
    DATA.mkdir(exist_ok=True)
    if LOCK.exists():
        try:
            os.kill(int(LOCK.read_text()), 0); sys.exit('viral: another run is active')
        except (ProcessLookupError, ValueError):
            LOCK.unlink()
    LOCK.write_text(str(os.getpid()))
    try:
        if free_gb() < MIN_FREE_GB:
            sys.exit(f'viral: ABORT, free disk below {MIN_FREE_GB} GB')
        chans, vids = load(CH_F, {}), load(VID_F, {})
        rid, rh = roster()
        if a in ('run', 'scan'):
            if a == 'run':
                if rendering():
                    sys.exit('viral: a render is running; skipped (use `scan` to continue light steps)')
                for stage in (discover, api_search):
                    stage(chans, vids); save(CH_F, chans); save(VID_F, vids)
            scan_channels(chans, vids, rid); save(CH_F, chans); save(VID_F, vids)
            fetch_dates(vids, chans); save(CH_F, chans); save(VID_F, vids)
            fetch_captions(score(vids, chans, rid, rh))
        rows = finish(score(vids, chans, rid, rh))
        nb, nn = section(rows, chans, rid, rh)
        log(f"done: {len(rows)} videos scored, {nb} breakouts, {nn} channels not on roster, stats {STATS}")
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
