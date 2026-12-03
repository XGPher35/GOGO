#!/usr/bin/env python3
"""info_digest.py ROOT prepare | done FILE [FILE ...]   -- info_dump digest helper (run on request only).

prepare: lists NEW files in WORK/notes/info_dump/ (not in _digested.json; skips the ChatGPT-skills PDF and _* files)
         and writes _queue.json: [{file, read_path, words, mode}]. Files over BIG_WORDS (e.g. jojo_shorts_10_researched_ideas.md)
         get an excerpt (headings + list/table lines only) in _excerpts/<name>.txt; read that, not the full file.
Then one Sonnet subagent per queued file reads read_path and appends its section to _digest.md
(per file: idea candidates with sources, craft tips, junk = skip). Then: done FILE ... records them in _digested.json.
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import datetime, json, os, re, sys

BIG_WORDS = 4000
SKIP = re.compile(r'chatgpt skills', re.I)


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    D = os.path.join(fr_paths.at(a[0]).work, 'notes', 'info_dump')
    dj = os.path.join(D, '_digested.json')
    done = json.load(open(dj)) if os.path.exists(dj) else {}
    if a[1] == 'done':
        for f in a[2:]:
            p = os.path.join(D, f); done[f] = {'digested': datetime.date.today().isoformat(), 'mtime': os.path.getmtime(p)}
        json.dump(done, open(dj, 'w'), indent=1); print('recorded', len(a[2:])); return
    q = []
    for f in sorted(os.listdir(D)):
        p = os.path.join(D, f)
        if f.startswith('_') or not os.path.isfile(p) or SKIP.search(f): continue
        if f in done and done[f].get('mtime') == os.path.getmtime(p): continue
        if f.lower().endswith('.pdf'):
            q.append(dict(file=f, read_path=p, words=None, mode='pdf')); continue
        t = open(p, encoding='utf-8', errors='replace').read(); n = len(t.split())
        if n > BIG_WORDS:
            os.makedirs(os.path.join(D, '_excerpts'), exist_ok=True)
            ex = [l for l in t.splitlines() if re.match(r'\s*(#|\||[-*] |\d+[.)] )', l)]
            rp = os.path.join(D, '_excerpts', os.path.splitext(f)[0] + '.txt'); open(rp, 'w', encoding='utf-8').write('\n'.join(ex))
            q.append(dict(file=f, read_path=rp, words=n, mode='headings+lists only'))
        else:
            q.append(dict(file=f, read_path=p, words=n, mode='full'))
    json.dump(q, open(os.path.join(D, '_queue.json'), 'w'), indent=1)
    for x in q: print(x['file'], x['words'], x['mode'], '->', x['read_path'])
    print(len(q), 'new file(s) queued')


if __name__ == '__main__':
    main()
