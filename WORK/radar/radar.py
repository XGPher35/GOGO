#!/usr/bin/env python3
"""Radar v1: nightly, ZERO AI tokens. Plain Python + existing tools.
  radar.py own | comp | viral | report | all   (viral = v2 viral finder, viral.py)
Writes Docs/RADAR.md (previous kept as RADAR_prev.md). Data in WORK/radar/data/, logs in WORK/radar/logs/.
"""
import csv, datetime as dt, json, os, shutil, statistics as st, subprocess, sys, time
from pathlib import Path

ROOT = Path('/mnt/d/$JJFAD')
WORK = ROOT / 'WORK'
HERE = Path(__file__).resolve().parent
DATA, LOGS = HERE / 'data', HERE / 'logs'
PY = '/home/arjit/.venvs/jjfad/bin/python'
STATS = WORK / 'pipeline/07_analytics/yt_stats.py'
FEED = WORK / 'pipeline/02_ideas/feeds/yt_channels.py'
UPLOADS = ROOT / 'catalog/uploads.csv'
DEMAND = ROOT / 'catalog/demand'
INBOX = ROOT / 'Docs/inbox'
REPORT = ROOT / 'Docs/RADAR.md'
SEEN = DATA / 'inbox_seen.json'
STATE = DATA / 'state.json'          # per-step status + time, read by the report's run log
LOCK = HERE / 'radar.lock'
MIN_FREE_GB = 15
TIMEOUT = {'own': 1500, 'comp': 2700, 'viral': 3000}
TODAY = dt.date.today().isoformat()
NOW = time.time()
LOG = []


def log(msg):
    line = f"[{dt.datetime.now():%H:%M:%S}] {msg}"
    LOG.append(line)
    print(line, flush=True)


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def set_state(step, status, note=''):
    s = load_state()
    s[step] = {'status': status, 'note': note, 'at': dt.datetime.now().isoformat(timespec='seconds')}
    STATE.write_text(json.dumps(s, indent=1))


def free_gb():
    return shutil.disk_usage('/mnt/d').free / 1e9


def rendering():
    """True if a real render (node/remotion/ffmpeg-ish process) runs; ignores shells and pgrep itself."""
    p = subprocess.run(['pgrep', '-af', 'render.mjs|remotion'], capture_output=True, text=True)
    me = str(os.getpid())
    for l in p.stdout.splitlines():
        pid, _, cmd = l.partition(' ')
        if pid == me or 'pgrep' in cmd or 'radar.py' in cmd or cmd.split(' ')[0].rsplit('/', 1)[-1] in ('bash', 'sh', 'zsh', 'fish'):
            continue
        return True
    return False


def run_tool(step, cmd, timeout):
    """Run an existing tool; never raises. Returns True on success."""
    log(f"{step}: running {' '.join(Path(c).name if '/' in c else c for c in cmd)} (timeout {timeout}s)")
    try:
        if step == 'own':
            cmd = ['nice', '-n', '19', 'ionice', '-c3'] + cmd
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=str(HERE))
    except subprocess.TimeoutExpired:
        log(f"{step}: TIMEOUT after {timeout}s")
        set_state(step, 'FAILED', f'timeout {timeout}s')
        return False
    except Exception as e:
        log(f"{step}: ERROR {e}")
        set_state(step, 'FAILED', str(e)[:100])
        return False
    tail = (p.stdout.strip().splitlines() or [''])[-1][:160]
    err = (p.stderr.strip().splitlines() or [''])[-1][:160]
    log(f"{step}: exit {p.returncode}; last out: {tail}" + (f"; last err: {err}" if err else ''))
    if p.returncode != 0:
        set_state(step, 'FAILED', f'exit {p.returncode}: {err or tail}'[:160])
        return False
    return True


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def rd(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


# ---------- own ----------
def own_rows():
    """Last 14 uploads with score vs the median of up to 10 nearest uploads (by date), d7 else d3 views."""
    allr = sorted(rd(UPLOADS), key=lambda r: r['published_utc'])
    def basis(r):
        return num(r['d7_views']) if num(r['d7_views']) is not None else num(r['d3_views'])
    has = [r for r in allr if basis(r) is not None]
    out = []
    for r in allr[-14:]:
        b = basis(r)
        score = None
        if b is not None and r in has:
            i = has.index(r)
            nb = [basis(x) for x in has[max(0, i - 5):i] + has[i + 1:i + 6]]
            if nb and st.median(nb) > 0:
                score = b / st.median(nb)
        out.append((r, score))
    return out


def monetisation():
    """(engaged_90d, subs, label). API for both; fall back to uploads.csv sums."""
    sys.path.insert(0, str(WORK / 'pipeline/07_analytics'))
    eng, subs, label = None, None, ''
    try:
        import yt_api
        end = dt.date.today() - dt.timedelta(days=1)
        r = yt_api.report(startDate=str(end - dt.timedelta(days=89)), endDate=str(end), metrics='engagedViews')
        eng = int(r['rows'][0][0])
        label = 'API, channel total, last 90 days (to yesterday)'
        c = yt_api.get('https://www.googleapis.com/youtube/v3/channels', part='statistics', mine='true')
        subs = int(c['items'][0]['statistics']['subscriberCount'])
    except BaseException as e:  # yt_api may sys.exit
        log(f"monetisation API failed ({str(e)[:100]}); falling back to uploads.csv")
    if eng is None:
        cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=90)
        eng = int(sum(num(r['life_engaged']) or 0 for r in rd(UPLOADS)
                      if dt.datetime.fromisoformat(r['published_utc']) >= cut))
        label = 'uploads.csv sum of lifetime engaged, uploads from last 90 days (approximation)'
    if subs is None:
        subs = int(sum(num(r['life_subs_net']) or 0 for r in rd(UPLOADS)))
        label += '; subs = sum of per-upload net subs (approximation)'
    return eng, subs, label


def step_own():
    if not (STATS.exists() and UPLOADS.parent.exists()):
        set_state('own', 'FAILED', 'missing yt_stats.py'); return
    ok = run_tool('own', [PY, str(STATS), str(ROOT)], TIMEOUT['own'])
    if ok:
        set_state('own', 'ok', f'uploads.csv refreshed')
    else:
        log('own: continuing with the existing uploads.csv (stale)')
    try:
        eng, subs, label = monetisation()
        (DATA / 'monet.json').write_text(json.dumps({'date': TODAY, 'engaged_90d': eng, 'subs': subs, 'label': label}))
    except Exception as e:
        log(f"own: monetisation failed: {e}")


# ---------- comp ----------
def outliers():
    files = sorted(DEMAND.glob('yt_20*.csv'))
    if not files:
        return [], None
    src = files[-1]
    seen, rows = set(), []
    for r in rd(src):
        if r['role'] == 'competitor' and r['video_id'] not in seen:
            seen.add(r['video_id']); rows.append(r)
    by = {}
    for r in rows:
        v = num(r['views'])
        if v is not None:
            by.setdefault(r['channel'], []).append(v)
    med = {c: st.median(v) for c, v in by.items() if len(v) >= 5}
    out = []
    for r in rows:
        v, age = num(r['views']), num(r['age_hours'])
        m = med.get(r['channel'])
        if v is None or age is None or not m or age > 14 * 24:
            continue
        ratio = v / m
        if ratio >= 3:
            out.append({'date': TODAY, 'channel': r['channel'], 'title': r['title'], 'views': int(v),
                        'channel_median': int(m), 'ratio': round(ratio, 1), 'age_days': round(age / 24, 1),
                        'duration_s': r['duration'], 'tier': '5x' if ratio >= 5 else '3x', 'url': r['url']})
    out.sort(key=lambda o: -o['ratio'])
    return out, src


def step_comp():
    if not FEED.exists():
        set_state('comp', 'FAILED', 'missing yt_channels.py'); return
    ok = run_tool('comp', [PY, str(FEED), str(ROOT)], TIMEOUT['comp'])
    if not ok:
        log('comp: feed failed/partial; using the newest existing yt_*.csv')
    try:
        out, src = outliers()
        if src is None:
            set_state('comp', 'FAILED', 'no yt_*.csv'); return
        p = DATA / f'outliers_{TODAY}.csv'
        cols = ['date', 'channel', 'title', 'views', 'channel_median', 'ratio', 'age_days', 'duration_s', 'tier', 'url']
        with open(p, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
        log(f"comp: {len(out)} outliers (>=3x), {sum(o['tier'] == '5x' for o in out)} at >=5x -> {p.name} (source {src.name})")
        if ok:
            set_state('comp', 'ok', f'{len(out)} outliers from {src.name}')
        else:
            set_state('comp', 'PARTIAL', f'feed failed; used {src.name}')
    except Exception as e:
        log(f"comp: outlier calc failed: {e}")
        set_state('comp', 'FAILED', str(e)[:100])


# ---------- report ----------
def inbox_section():
    seen = {}
    try:
        seen = json.loads(SEEN.read_text())
    except Exception:
        pass
    old_files, old_links = set(seen.get('files', [])), set(seen.get('links', []))
    files = sorted(p.name for p in INBOX.iterdir() if p.is_file() and p.name != 'links.txt') if INBOX.exists() else []
    links = []
    lp = INBOX / 'links.txt'
    if lp.exists():
        links = [l.strip() for l in lp.read_text(errors='replace').splitlines() if l.strip() and not l.strip().startswith('#')]
    nf, nl = [f for f in files if f not in old_files], [l for l in links if l not in old_links]
    L = []
    L.append(f"New files ({len(nf)}): " + (', '.join(nf) if nf else 'none'))
    L.append(f"New links ({len(nl)}):" + ('' if nl else ' none'))
    L += [f"- {l}" for l in nl]
    SEEN.write_text(json.dumps({'files': files, 'links': links}))
    return L


def fmt_n(n):
    return f"{n:,.0f}" if n is not None else '-'


def step_report():
    try:
        L = [f"# Radar {TODAY}", '', '_Auto-generated, no AI. Phone-friendly._', '', '## 1. Own channel']
        rows = own_rows()
        L += ['', '| # | title | d1 | d3 | eng d3 | avg% | like% | subs | score |', '|--:|--|--:|--:|--:|--:|--:|--:|--:|']
        for r, sc in rows:
            lr = num(r['d3_like_rate'])
            L.append(f"| {r['upload_no'] or r['published_utc'][5:10]} | {r['title'][:38]} | {fmt_n(num(r['d1_views']))} | {fmt_n(num(r['d3_views']))} | "
                     f"{fmt_n(num(r['d3_engaged']))} | {r['d3_avg_view_pct'] or '-'} | {f'{lr*100:.1f}' if lr is not None else '-'} | "
                     f"{r['d3_subs_net'] or '-'} | {f'{sc:.1f}x' if sc else '-'} |")
        L += ['', 'Score = d7 (else d3) views / median of 10 nearest uploads. 1.0x = normal.']
        sc = [(s, r) for r, s in rows if s]
        if sc:
            b, w = max(sc, key=lambda x: x[0]), min(sc, key=lambda x: x[0])
            L += ['', f"Best: #{b[1]['upload_no']} {b[1]['title'][:50]} ({b[0]:.1f}x)", f"Worst: #{w[1]['upload_no']} {w[1]['title'][:50]} ({w[0]:.1f}x)"]
        if rows:
            L.append(f"Own data through {rows[-1][0]['data_through']} (fetched {rows[-1][0]['fetched']}).")
        try:
            m = json.loads((DATA / 'monet.json').read_text())
            L += ['', '**Monetisation progress**',
                  f"- Engaged views 90d: {m['engaged_90d']:,} / 10,000,000 ({m['engaged_90d']/1e5:.1f}%)",
                  f"- Subs: {m['subs']:,} / 1,000 ({m['subs']/10:.1f}%)", f"- Source: {m['label']} (as of {m['date']})"]
        except Exception:
            L += ['', 'Monetisation progress: not available (own step has not produced data).']

        L += ['', '## 2. Competitor outliers (last 14 days, top 15)', '']
        try:
            of = sorted(DATA.glob('outliers_*.csv'))[-1]
            o = rd(of)[:15]
            if o:
                L += ['| x | channel | title | views | age | s |', '|--:|--|--|--:|--:|--:|']
                for x in o:
                    L.append(f"| {x['ratio']}{'*' if x['tier'] == '5x' else ''} | {x['channel']} | [{x['title'][:55].replace('|', '/')}]({x['url']}) | "
                             f"{int(x['views']):,} | {float(x['age_days']):.0f}d | {x['duration_s'] or '-'} |")
                L += ['', 'x = views / channel median of recent Shorts. * = 5x or more. Titles are the idea signal.']
            else:
                L.append('No outliers at 3x or more.')
            L.append(f"(from {of.name})")
        except IndexError:
            L.append('No outlier data yet (run `radar.py comp`).')

        L += ['', '## 3. Inbox', ''] + inbox_section()
        vs = DATA / 'viral_section.md'
        tail_viral = vs.read_text(encoding='utf-8') if vs.exists() else ''
        L += ['', '## 4. Run log']
        stt = load_state()
        for k in ('own', 'comp', 'viral'):
            s = stt.get(k)
            L.append(f"- {k}: {s['status']} at {s['at']} {s['note']}" if s else f"- {k}: never run")
        for label, p in (('uploads.csv', UPLOADS), ('competitor feed', max(DEMAND.glob('yt_20*.csv'), default=None))):
            if p and p.exists():
                age = (time.time() - p.stat().st_mtime) / 3600
                L.append(f"- freshness {label}: {p.name} updated {age:.0f} h ago{' (STALE)' if age > 36 else ''}")
        L.append(f"- free disk /mnt/d: {free_gb():.0f} GB")
        L += ['- this run:'] + [f"  - {l}" for l in LOG[-15:]]
        if REPORT.exists():
            shutil.copy2(REPORT, REPORT.with_name('RADAR_prev.md'))
        REPORT.write_text('\n'.join(L) + '\n' + ('\n' + tail_viral if tail_viral else ''), encoding='utf-8')
        log(f"report: wrote {REPORT}")
        set_state('report', 'ok')
    except Exception as e:
        log(f"report: FAILED {e}")
        set_state('report', 'FAILED', str(e)[:100])


def step_viral():
    """Radar v2 viral finder (viral.py, zero AI). Writes data/viral_section.md, appended by the report."""
    ok = run_tool('viral', [PY, str(HERE / 'viral.py'), 'run'], TIMEOUT['viral'])
    set_state('viral', 'ok' if ok else 'FAILED', 'see data/viral_latest.csv')


STEPS = {'own': step_own, 'comp': step_comp, 'viral': step_viral, 'report': step_report}


def main():
    a = sys.argv[1] if len(sys.argv) > 1 else ''
    if a not in ('own', 'comp', 'viral', 'report', 'all'):
        sys.exit(__doc__)
    for d in (DATA, LOGS):
        d.mkdir(exist_ok=True)
    try:  # lock: one run at a time (O_EXCL; stale if pid dead)
        if LOCK.exists():
            try:
                _pid = int(LOCK.read_text().strip())
                os.kill(_pid, 0)
                if 'radar.py' not in Path(f'/proc/{_pid}/cmdline').read_text():  # pid reused after reboot
                    raise ProcessLookupError
                print('another radar run is active; exiting'); return
            except (ProcessLookupError, ValueError, PermissionError, FileNotFoundError):
                LOCK.unlink(missing_ok=True)
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
    except FileExistsError:
        print('another radar run is active; exiting'); return
    try:
        log(f"radar {a} start; free disk {free_gb():.0f} GB")
        if free_gb() < MIN_FREE_GB:
            log(f"ABORT: free disk below {MIN_FREE_GB} GB"); return
        steps = ['own', 'comp', 'viral', 'report'] if a == 'all' else [a]
        for s in steps:
            if s in ('comp', 'viral'):  # heavy: wait for a render to end, 3 tries, 20 min apart
                for _try in range(3):
                    if not rendering():
                        break
                    log(f"{s}: render running; waiting 20 min (try {_try + 1}/3)")
                    time.sleep(1200)
            # 'own' is a light API pull: runs even while rendering, at low priority (see run_tool)
            if s in ('comp', 'viral') and rendering():
                log(f"{s}: SKIPPED, a render is running")
                set_state(s, 'SKIPPED', 'render running')
                continue
            try:
                STEPS[s]()
            except BaseException as e:
                log(f"{s}: CRASH {e!r}")
                set_state(s, 'FAILED', repr(e)[:100])
        log('radar done')
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
