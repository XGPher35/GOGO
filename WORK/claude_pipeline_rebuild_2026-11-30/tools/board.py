#!/usr/bin/env python3
"""Local planning board: board.json -> BOARD.html (one page, no internet, nothing published).

Usage:  python3 tools/board.py        (then open /mnt/d/$JJFAD/Docs/BOARD.html in a browser)

board.json holds videos[] and ideas[]. For a video with "plan": "<slug>", the script, clip list and
handoff notes are read live from plans/<slug>/ so they never go stale. Links are local file paths.
"""
import html, json
from pathlib import Path

W = Path(__file__).resolve().parents[1]
OUT = Path('/mnt/d/$JJFAD/Docs')   # the creator's docs folder (local only)
B = json.loads((W / 'board.json').read_text())
e = html.escape
STATUS = {'posted': ('#3a3', 'POSTED'), 'ready': ('#2a7', 'READY (on phone)'), 'rendered': ('#29a', 'RENDERED'),
          'built': ('#a82', 'BUILT, needs render'), 'voice': ('#c80', 'SCRIPT + VOICE'), 'script': ('#c60', 'SCRIPT'),
          'blocked': ('#c33', 'BLOCKED'), 'idea': ('#777', 'IDEA')}

def link(p, label=None):
    p = (W / p) if not str(p).startswith('/') else Path(p)
    return f'<a href="file://{e(str(p))}">{e(label or p.name)}</a>' if p.exists() else f'<span class="miss">{e(label or p.name)} (missing)</span>'

def plan_bits(slug):
    P = W / 'plans' / slug
    s = (P / 'script_text.txt').read_text().strip() if (P / 'script_text.txt').exists() else ''
    clips = sorted(f.name for d in ('video', 'images') for f in (P / 'public' / d).glob('*') if f.is_file()) if P.exists() else []
    ho = (P / 'HANDOFF.md').read_text().strip() if (P / 'HANDOFF.md').exists() else ''
    return s, clips, ho

rows = []
for v in B['videos']:
    col, lab = STATUS.get(v['status'], ('#777', v['status']))
    script, clips, ho = plan_bits(v['plan']) if v.get('plan') else (v.get('script', ''), [], '')
    files = [link(f) for f in v.get('files', [])]
    if v.get('plan'):
        files = [link(f"plans/{v['plan']}/script_v1.md", 'script + sources'), link(f"plans/{v['plan']}/brief.json", 'brief')] + files
    det = ''.join(f'<h4>{k}</h4><div>{x}</div>' for k, x in [
        ('Sources (quotes)', '<br>'.join(e(s) for s in v.get('sources', []))),
        ('Alternatives', '<br>'.join(e(s) for s in v.get('alts', []))),
        ('Next step / blocker', e(v.get('next', ''))),
        ('Files', ' · '.join(files)),
        ('Clips in the plan', e(', '.join(clips)) or '—'),
        ('Build notes', f'<pre>{e(ho)}</pre>' if ho else '—')] if x)
    rows.append(f'''<tr class="row"><td>{e(v["date"])}</td><td>{e(v.get("slot",""))}</td><td><b>{e(v["title"])}</b></td>
<td>{e(v.get("cat",""))}</td><td><span class="st" style="background:{col}">{lab}</span></td>
<td><details><summary>script</summary><p class="sc">{e(script) or "—"}</p></details></td>
<td><details><summary>details</summary>{det}</details></td></tr>''')

ideas = ''.join(f'<tr><td>{e(str(i.get("n","")))}</td><td>{e(i["idea"])}</td><td>{e(i.get("src",""))}</td><td>{e(i.get("cat",""))}</td><td>{e(i.get("note",""))}</td></tr>' for i in B['ideas'])
MC = {'ok': '#2a7', 'partial': '#c80', 'broken': '#c33', 'building': '#36c', 'old': '#555'}
mods = ''.join(f'<tr><td>{e(m["name"])}</td><td>{e(m["does"])}</td><td><span class="st" style="background:{MC.get(m["state"],"#777")}">{e(m["stateText"])}</span></td></tr>' for m in B['modules'])
cards = ''.join(f'''<div class="card"><h3>{e(m["name"])} <span class="st" style="background:{MC.get(m["state"],"#777")}">{e(m["stateText"])}</span></h3>
<p>{e(m["does"])}</p><table class="kv"><tr><th>In</th><td>{e(m["inp"])}</td></tr><tr><th>Out</th><td>{e(m["out"])}</td></tr>
<tr><th>How</th><td><code>{e(m["run"])}</code></td></tr><tr><th>Files</th><td>{" · ".join(link(f) for f in m["files"]) or "—"}</td></tr>
<tr><th>Problems / notes</th><td>{"<br>".join(e(i) for i in m["issues"]) or "—"}</td></tr></table></div>''' for m in B['modules'])
page = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Fermi board</title><style>
body{{font:14px system-ui,sans-serif;background:#111;color:#ddd;margin:20px}} h1{{margin:0 0 4px}} .sub{{color:#888;margin-bottom:16px}}
table{{border-collapse:collapse;width:100%;margin-bottom:28px}} td,th{{border-bottom:1px solid #333;padding:6px 8px;vertical-align:top;text-align:left}}
th{{color:#aaa;font-weight:600}} .st{{color:#fff;padding:2px 7px;border-radius:4px;font-size:12px;white-space:nowrap}}
summary{{cursor:pointer;color:#7af}} .sc{{max-width:520px;white-space:pre-wrap}} pre{{white-space:pre-wrap;font-size:12px;color:#aaa}}
h4{{margin:10px 0 2px;color:#fc6}} a{{color:#7af}} .miss{{color:#a55}} h2{{border-bottom:2px solid #444;padding-bottom:4px}}
</style></head><body><h1>Fermi Requiem board <a href="MODULES.html" style="font-size:14px">modules →</a></h1><div class="sub">updated {e(B["updated"])} · local file only · goal: {e(B.get("goal",""))}</div>
<h2>Videos</h2><table><tr><th>Date</th><th>Slot (NPT)</th><th>Video</th><th>Cat</th><th>Status</th><th>Script</th><th>More</th></tr>{"".join(rows)}</table>
<h2>Idea bank</h2><table><tr><th>#</th><th>Idea</th><th>Source</th><th>Cat</th><th>Note</th></tr>{ideas}</table>
<h2>Pipeline modules <a href="MODULES.html" style="font-size:14px">(full detail →)</a></h2><table><tr><th>Module</th><th>What it does</th><th>State</th></tr>{mods}</table>
<p class="sub">Categories: C1 appearance · C2 Araki's experiences · C3 relationships/emotions · C4 creative decisions · C5 Araki opinions/villain stances · C6 stands/mechanics (weak)</p>
</body></html>'''
(OUT / 'BOARD.html').write_text(page)
style = page.split('<style>')[1].split('</style>')[0] + '.card{border:1px solid #333;border-radius:6px;padding:10px 14px;margin:0 0 14px;max-width:1000px} .kv th{width:130px;color:#fc6} code{color:#9d9;white-space:pre-wrap}'
flow = ' → '.join(e(m["name"].split(' ', 1)[1]) for m in B['modules'][:12])
mpage = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Fermi modules</title><style>{style}</style></head><body>
<h1>Pipeline modules <a href="BOARD.html" style="font-size:14px">← board</a></h1><div class="sub">updated {e(B["updated"])} · local file only · W = {e(str(W))}</div>
<p><b>Flow:</b> {flow}. Then: Stats + findings, and Maintenance run alongside.</p><p>Cards 1–14 = build side (Dec). R = radar. S1–S10 = supply side (Nov, <code>WORK/MODULES.md</code>); grey = old/replaced. Where everything lives: <code>Docs/MAP.md</code>.</p>{cards}</body></html>'''
(OUT / 'MODULES.html').write_text(mpage)
print('wrote', OUT / 'BOARD.html', 'and MODULES.html')
