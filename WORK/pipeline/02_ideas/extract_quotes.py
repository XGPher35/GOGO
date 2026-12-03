#!/usr/bin/env python3
"""Deterministic Araki-quote extractor. Usage: extract_quotes.py ROOT  -> ROOT/library/text/quotes.csv
No LLM calls. Lexicons in lexicons.json / characters.json beside this script."""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else fr_paths.default_root()
LEX = json.load(open(os.path.join(HERE, 'lexicons.json'), encoding='utf-8'))
CH = json.load(open(os.path.join(HERE, 'characters.json'), encoding='utf-8'))

CJK = re.compile(r'[぀-ヿ㐀-䶿一-鿿ｦ-ﾟ]')
STOP = re.compile(r'^(interview recorded|originally published|\[?translated by|\[?translation by|gallery$|full afterword|inside illustration|site navigation|source:|notes?:?$|references?$|navigation)', re.I)
LABEL = re.compile(r"^([A-Z][\w.'\-]*(?:\s+[A-Za-z][\w.'\-]*){0,3})\s*[:：]\s*(.*)$")
DASH = re.compile(r'^[—―–─━]{1,3}\s*|^-{2,}\s*|^[-–•]\s+(?=[A-Z"“])|^-(?=[A-Z"“])')  # last: "-Question" with no space
# Latin-script non-English paragraphs (e.g. the Italian original after an English translation)
EN_FUNC = set('the a an and or but of to in on at for with is are was were be been it this that i you he she we they my your his her not do did have has had as by from so if what which who when how there their me'.split())
FOREIGN_FUNC = set('il lo la le gli di da del della dei che è e per con non una uno sono mi ho ha ma come più anche nel nella questo questa molto sua suo loro ci si de des du et est pour pas les une dans qui au el los las y en por para con es un que der die das und ist nicht mit ich ein eine'.split())


def foreign_line(l):
    w = re.findall(r"[^\W\d_]+", l.lower())
    if len(w) < 8: return False
    en = sum(x in EN_FUNC for x in w) / len(w)
    fo = sum(x in FOREIGN_FUNC for x in w) / len(w)
    return fo >= 0.15 and fo > 2.5 * en  # ratio, since Italian/French "a", "i", "e" also look English
ARAKI_LABELS = {'araki', 'hirohiko araki', 'hirohiko', 'araki-sensei', 'araki sensei', 'a', 'araki hirohiko'}
QLABELS = {'q', 'question', 'interviewer', 'i', 'editor', 'interviewers'}
CREDIT = re.compile(r'photo|editing|interview and|interview by|translat|text by|^text$|illustrat|cooperat|compos|written|coordinat|transcri|supervis|^date|^venue|^location|^published', re.I)
NOT_NAMES = {'note', 'notes', 'translation', 'translator', 'source', 'published', 'caption', 'title', 'editor note', 'tn', 'translators note', "translator's note"}


def compile_lex():
    out = {}
    for tag, terms in LEX['stakes'].items():
        parts = []
        for t in terms:
            star = t.endswith('*')
            core = re.escape(t.rstrip('*').lower()).replace(r'\ ', r'\s+')
            parts.append(core + (r'\w*' if star else r'\b'))
        out[tag] = re.compile(r"(?<![\w'’])(?:" + '|'.join(parts) + ')', re.I)
    return out
STAKE_RE = compile_lex()
VAGUE_RE = re.compile('|'.join(re.escape(v) for v in LEX['vague']), re.I)
PLACE_RE = re.compile(r'\b(?:' + '|'.join(re.escape(p.rstrip('*')) + (r'\w*' if p.endswith('*') else '') for p in LEX['places']) + r')\b')

CHAR_RES = []
for name, (part, spell) in CH['characters'].items():
    rx = re.compile(r'(?<![\w])(?:' + '|'.join(re.escape(s) for s in sorted(set(spell), key=len, reverse=True)) + r')(?![\w])')
    CHAR_RES.append((name, part, rx))
SERIES_RES = [(re.compile(r'\b' + re.escape(k) + r'\b', re.I), v) for k, v in CH['series'].items()]
PART_RE = re.compile(r'\bPart\s*(?:No\.?\s*)?([1-9])\b', re.I)
ORD = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9}
PART_ORD_RE = re.compile(r'\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)\s+part\b', re.I)
PART_SORT = ['Part 1', 'Part 2', 'Part 3', 'Part 4', 'Part 5', 'Part 6', 'Part 7', 'Part 8', 'Part 9', 'OVA', 'Rohan', 'Baoh', 'Other']


def jp_line(l):
    n = len(CJK.findall(l))
    return n >= 3 or (n and n / max(1, len(l)) > .25)


def english_lines(text, extra=False):
    """English translation section only: after 'Translation Transcript' marker, up to first Japanese line / footer.
    extra=True -> (first_lines, [later_section_lines, ...]): bilingual pages repeat the marker once per
    section (JP block, then EN block); later sections the first pass never reached are returned separately
    so they are parsed on their own and their quotes appended (existing quote ids stay put)."""
    L = [l.strip() for l in text.replace('\r', '').split('\n')]
    L = [l for l in L if l]
    is_mark = lambda l: l.replace(' ', '').lower() == 'translationtranscript'
    marks = [i for i, l in enumerate(L) if is_mark(l)]
    start = marks[0] + 1 if marks else 0
    if not marks:
        for i, l in enumerate(L):
            if l.lower() == 'interview':
                start = i + 1; break
    out, used = _english_segment(L[start:])
    if not extra:
        return out
    reached = start + used
    later = [m for m in marks if m >= reached]
    segs = []
    for k, m in enumerate(later):
        end = later[k + 1] if k + 1 < len(later) else len(L)
        seg, _ = _english_segment(L[m + 1:end])
        if seg: segs.append(seg)
    return out, segs


def _english_segment(seg):
    """-> (english lines, number of seg lines consumed before the stop)."""
    M, src = [], []
    for j, l in enumerate(seg):
        if l in ('\u201d', '"', '\u2019') and M: M[-1] += ' ' + l; src[-1] = j
        elif M and M[-1] in ('\u201c', '"'): M[-1] += l; src[-1] = j
        else: M.append(l); src.append(j)
    out = []
    fl = [foreign_line(l) for l in M]
    for i, l in enumerate(M):   # short lines next to a foreign line that lean foreign (too short for foreign_line)
        if not fl[i] and ((i and fl[i - 1]) or (i + 1 < len(M) and fl[i + 1])):
            w = re.findall(r"[^\W\d_]+", l.lower())
            fo, en = sum(x in FOREIGN_FUNC for x in w), sum(x in EN_FUNC for x in w)
            fl[i] = fo >= 1 and fo > en
    for i, l in enumerate(M):
        if fl[i]:
            continue
        if jp_line(l) or STOP.match(l):
            if out and (jp_line(l) or STOP.match(l)):
                return out, src[i]
            continue
        out.append(l)
    return out, len(seg)


def norm_label(x):
    x = re.sub(r'^(mr|mrs|ms|dr)\.?\s+', '', x.strip(), flags=re.I)
    return re.sub(r'[- ]?sensei$', '', x, flags=re.I).strip()


def split_label(l):
    """-> (kind, speaker, text) kind in label/dash/plain"""
    m = LABEL.match(l.lstrip("'‘’ "))
    if m and m.group(1).lower() not in NOT_NAMES and len(m.group(1).split()) <= 4 and not CREDIT.search(m.group(1)):
        return 'label', norm_label(m.group(1)), m.group(2).strip()
    if DASH.match(l):
        return 'dash', 'Q', DASH.sub('', l, count=1).strip()
    return 'plain', None, l


def clean(s):
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def trunc(s, n):
    if len(s) <= n: return s
    cut = s[:n]
    k = max(cut.rfind('. '), cut.rfind('? '), cut.rfind('! '), cut.rfind('.) '))
    if k > n * .5: return cut[:k + 1].strip()
    return cut[:cut.rfind(' ')].strip() + '...'


def parse_turns(lines, sole_araki, first_araki=False):
    """Return list of (is_araki, question, text). Handles labelled, dash-question, quote-mode, essay-mode."""
    parsed = [split_label(l) for l in lines]
    labels = Counter(p[1].lower() for p in parsed if p[0] == 'label')
    n_araki = sum(c for k, c in labels.items() if k in ARAKI_LABELS and k != 'a')
    has_q = any(k in QLABELS for k in labels)
    a_ok = labels.get('a', 0) >= 2 and n_araki == 0
    araki_set = {k for k in ARAKI_LABELS if k != 'a'} | ({'a'} if a_ok else set())
    n_lab = sum(labels.values())
    turns = []  # (speaker_label or None, text)
    mode = None
    if n_lab >= 3 and (n_araki or a_ok):
        mode = 'labelled'
        is_ar = lambda sp: sp.lower() in araki_set
        # style: interviewer lines are unlabelled plain lines right before an Araki label?
        pre_plain = tot = 0
        for i, p in enumerate(parsed):
            if p[0] == 'label' and is_ar(p[1]):
                tot += 1
                if i and parsed[i - 1][0] == 'plain': pre_plain += 1
        unl = tot and pre_plain / tot >= .6
        def heading(t):
            w = len(t.split())
            return (re.match(r'^[\'"“‘]', t) and re.search(r'["”’\']$', t) and '?' not in t and w <= 20) or (w <= 8 and not re.search(r'[.?!)"”]$', t))
        def qlike(t):
            return t.endswith('?') or (unl and len(t.split()) <= 60)
        res = []; cur = None; buf = []; qp = None   # cur: [is_araki, question, text]; qp: [text, end_idx]
        def add_cont(c, lines):
            for _, tx in lines:
                if len(tx.split()) >= 4 or re.search(r'[.!?)」”"]$', tx):
                    c[2] = (c[2] + ' ' + tx).strip()
        def resolve(next_araki):
            nonlocal qp, buf
            if not buf: return
            if cur is not None and cur[0]:
                cont = [b for b in buf if not heading(b[1])]
                qp = None
                if next_araki and cont and qlike(cont[-1][1]):
                    qp = [cont[-1][1], cont[-1][0]]; cont = cont[:-1]
                add_cont(cur, cont)
            elif cur is not None:
                add_cont(cur, [b for b in buf if not heading(b[1])])
                qp = [cur[2], buf[-1][0]]
            else:
                cont = [b for b in buf if not heading(b[1])]
                qp = [cont[-1][1], cont[-1][0]] if next_araki and cont and qlike(cont[-1][1]) else None
            buf = []
        for i, (kind, sp, tx) in enumerate(parsed):
            if kind in ('label', 'dash'):
                araki = kind == 'label' and is_ar(sp)
                resolve(araki)
                if araki:
                    q = qp[0] if qp and i - qp[1] <= 3 else ''
                    cur = [True, q, tx]; turns.append(cur); qp = None
                else:
                    cur = [False, '', tx]; qp = [tx, i]
                    turns.append(cur)
            elif cur is not None and not cur[0]:
                if len(tx.split()) >= 4 or re.search(r'[.!?)」”"]$', tx):
                    cur[2] = (cur[2] + ' ' + tx).strip(); qp = [cur[2], i]
            else:
                buf.append((i, tx))
        if cur is not None and cur[0] and buf:
            cont = [b for b in buf if not heading(b[1])]
            if cont and cont[-1][1].endswith('?'): cont = cont[:-1]
            add_cont(cur, cont)
        return mode, [(True, c[1], c[2]) for c in turns if c[0] and c[2]]
    ndash = sum(1 for p in parsed if p[0] == 'dash')
    if ndash >= 2:
        mode = 'dash'
        res = []; lastq = ''; qi = -99
        for i, (kind, sp, tx) in enumerate(parsed):
            if kind == 'dash':
                lastq = tx; qi = i
            elif kind == 'label':
                pass  # ignore stray labels
            elif qi < 0:
                pass  # intro/lede before the first question is the magazine's text, not Araki's
            else:
                if (sole_araki or first_araki) and len(tx.split()) >= 4:
                    res.append((True, lastq if i - qi <= 3 else '', tx)); lastq = ''
        return mode, res
    # unlabelled: quote-mode or essay-mode
    paras = [p[2] for p in parsed]
    qstart = [p for p in paras if p[:1] in '"“「']
    if len(qstart) >= 2:
        mode = 'quoted'
        res = []
        for p in paras:
            if p[:1] in '"“':
                spans = re.findall(r'[“"]([^”"]{25,})[”"]', p)
                for s in spans:
                    if len(s.split()) >= 6: res.append((True, '', s))
        return mode, res
    mode = 'essay'
    res = []
    for p in paras:
        if not sole_araki: continue
        w = len(p.split())
        if w < 12 or not re.search(r'[.!?)"”]$', p): continue
        if re.search(r'\bAraki(-sensei)?\b', p) and not re.search(r'\bI\b|\bmy\b', p): continue
        # a trailing question mark paragraph is likely an interviewer/heading question
        res.append((True, '', p))
    return mode, res


def count_specifics(t):
    nums = len(re.findall(r'\b\d[\d,.]*\b', t))
    places = len(PLACE_RE.findall(t))
    words = t.split()
    caps = sum(1 for i, w in enumerate(words) if i and re.match(r'^[A-Z][a-z]{2,}', w) and not re.search(r'[.!?]$', words[i - 1]) and w.strip('.,!?"\'') not in ('Japan', 'Japanese'))
    quoted = 1 if re.search(r'[“"][^”"]{4,}[”"]|[「][^」]{4,}[」]', t) else 0
    return nums, places, caps, quoted


def score(t, stakes, words):
    W = LEX['weights']
    ws = sorted((W[s] for s in stakes), reverse=True)
    sw = (ws[0] + 0.3 * sum(ws[1:])) if ws else W['none']
    nums, places, caps, quoted = count_specifics(t)
    spec = 1 + min(1.2, 0.10 * nums + 0.25 * places + 0.07 * caps + 0.3 * quoted)
    if words < 25: lf = max(0.15, words / 25)
    elif words <= 120: lf = 1.0
    else: lf = max(0.5, 1 - (words - 120) / 400)
    pen = 0.0
    if VAGUE_RE.search(t) and words < 40: pen += 1.0
    if words < 8: pen += 2.0
    elif words < 15: pen += 0.8
    if t.rstrip().endswith('?'): pen += 1.0
    return round(sw * spec * lf - pen, 2)


def detect_parts(t, title):
    s = set()
    for m in PART_RE.finditer(t): s.add('Part ' + m.group(1))
    for m in PART_ORD_RE.finditer(t): s.add('Part %d' % ORD[m.group(1).lower()])
    for rx, p in SERIES_RES:
        if rx.search(t): s.add(p)
    for name, part, rx in CHAR_RES:
        if rx.search(t) and part != 'Other': s.add(part)
    if re.search(r'\bOVA\b|\banime\b.*\b(OVA|1993|2000)\b', t): s.add('OVA')
    return sorted(s, key=PART_SORT.index)


def detect_chars(t):
    out = []
    for name, part, rx in CHAR_RES:
        if rx.search(t) and name not in ('OVA',): out.append(name)
    return out


def main():
    src = os.path.join(fr_paths.at(ROOT).text, 'sources.csv')
    outp = os.path.join(fr_paths.at(ROOT).text, 'quotes.csv')
    rows = list(csv.DictReader(open(src, encoding='utf-8')))
    stats = Counter(); modes = Counter(); out = []; seen = set()
    generic = {g.lower() for g in LEX.get('generic_topics', [])}
    for r in rows:
        sid = r['source_id']; p = os.path.join(ROOT, r['text_path']) if r['text_path'] else ''
        if not p or not os.path.isfile(p):
            stats['skip_nofile'] += 1; continue
        text = open(p, encoding='utf-8').read()
        note = r.get('wave') == 'notes'
        en, more = ([text.strip()], []) if note else english_lines(text, extra=True)
        if not note and sum(len(l.split()) for l in en) < 25:
            stats['skip_japanese_only'] += 1; continue
        if 'araki' not in r['speaker'].lower():
            stats['skip_no_araki'] += 1; continue
        spk = [s.strip() for s in re.split(r'[;/]', r['speaker'])]
        others = [s for s in spk if s and 'araki' not in s.lower() and not re.search(r'interviewer|staff|editor|unnamed|various', s, re.I)]
        sole = not others
        # Notes are already split and attributed by the source importer. Keep
        # the complete note (including short chapter comments) as one quote.
        mode, turns = ('note', [(True, '', text.strip())]) if note else parse_turns(en, sole, 'araki' in spk[0].lower())
        stats['sources_parsed'] += 1; modes[mode] += 1
        if not turns: stats['parsed_zero_quotes'] += 1; continue
        for seg in more:   # later bilingual sections, parsed on their own so turns don't bleed across
            if sum(len(l.split()) for l in seg) < 25: continue
            turns = list(turns) + list(parse_turns(seg, sole, False)[1]); stats['extra_sections'] += 1
        topics = [x.strip() for x in re.split(r';', r.get('index_subjects', '')) if x.strip() and x.strip().lower() not in generic][:8]
        n = 0
        for _, q, a in turns:
            a = clean(a if note else re.split(r'\s(?:Q|Question|Interviewer|Editor)\s*[:：]\s', a)[0]); q = clean(q)
            words = len(a.split())
            key = ('note', sid) if note else re.sub(r'\W+', '', a.lower())[:200]
            if key in seen: stats['drop_dup'] += 1; continue
            seen.add(key)
            if not a or (words < 5 and not note): stats['drop_short'] += 1; continue
            stakes = [t for t in ('ordeal', 'decision', 'emotion', 'research', 'trivia') if STAKE_RE[t].search(a)]
            n += 1
            ctx = a + ' ' + q + ' ' + r['title']
            out.append({
                'quote_id': '%s-q%03d' % (sid, n), 'source_id': sid, 'title': r['title'], 'date': r['date'],
                'speaker': 'Araki', 'question': trunc(q, 250), 'quote': trunc(a, 600), 'quote_full': a, 'words': words,
                'parts': ';'.join(detect_parts(ctx, r['title'])), 'characters': ';'.join(detect_chars(ctx)),
                'topics': ';'.join(topics), 'stakes': ';'.join(stakes), 'score': score(a, stakes, words),
                'translation': r['translation'], 'text_path': r['text_path'], 'parse_mode': mode})
    cols = ['quote_id', 'source_id', 'title', 'date', 'speaker', 'question', 'quote', 'quote_full', 'words', 'parts', 'characters', 'topics', 'stakes', 'score', 'translation', 'text_path', 'parse_mode']
    with open(outp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(out)
    st = Counter(); [st.update(o['stakes'].split(';') if o['stakes'] else ['none']) for o in out]
    print('sources total', len(rows), '| parsed', stats['sources_parsed'], '| zero-quote', stats['parsed_zero_quotes'],
          '| japanese-only skipped', stats['skip_japanese_only'], '| no file', stats['skip_nofile'], '| no Araki speaker', stats['skip_no_araki'])
    print('quotes', len(out), '| dup dropped', stats['drop_dup'], '| modes', dict(modes))
    print('stakes', dict(st))
    print('wrote', outp)

main()
