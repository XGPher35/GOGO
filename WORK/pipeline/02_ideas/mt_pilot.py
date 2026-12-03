"""Local MT pilot: Japanese-only Araki sources -> English with NLLB-200-distilled-600M (CTranslate2 int8, CPU).
Setup (once): ct2-transformers-converter --model facebook/nllb-200-distilled-600M --output_dir ~/.cache/jjfad_mt/nllb600_ct2 --quantization int8
Usage: mt_pilot.py LIST.json SOURCE_ID ...   (LIST.json = [[source_id, ..., path at index 5], ...]). Writes library/text/mt/<id>.en.txt"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import json, os, re, sys, time
import ctranslate2, transformers
R = fr_paths.default_root(); M = 'facebook/nllb-200-distilled-600M'
HEAD = 'MACHINE TRANSLATION, verify against the original before quoting'
CJK = re.compile(r'[぀-ヿ一-鿿]')
tok = transformers.AutoTokenizer.from_pretrained(M, src_lang='jpn_Jpan')
tr = ctranslate2.Translator(fr_paths.at(R).mt_model, device='cpu', inter_threads=1, intra_threads=4, compute_type='int8')

def run(sid, path):
    t0 = time.time()
    lines = open(path, encoding='utf-8').read().split('\n')
    items = [(n, s.strip()) for n, l in enumerate(lines) if len(CJK.findall(l)) >= 3
             for s in re.findall(r'[^。！？!?]+[。！？!?」』]*', l) if s.strip()]
    src = [tok.convert_ids_to_tokens(tok.encode(s, truncation=True, max_length=200)) for _, s in items]
    res = tr.translate_batch(src, target_prefix=[['eng_Latn']] * len(src), beam_size=4, max_batch_size=16,
                             batch_type='examples', max_decoding_length=200)
    en = [tok.decode(tok.convert_tokens_to_ids(x.hypotheses[0][1:]), skip_special_tokens=True).strip() for x in res]
    out, cur, buf = [], None, []
    for (n, _), t in zip(items, en):
        if n != cur:
            if buf: out.append(' '.join(buf))
            cur, buf = n, []
        buf.append(t)
    if buf: out.append(' '.join(buf))
    dt = time.time() - t0; chars = sum(len(s) for _, s in items)
    open(os.path.join(fr_paths.at(R).text, 'mt', '%s.en.txt' % sid), 'w', encoding='utf-8').write(
        HEAD + '\nModel: %s (CTranslate2 int8, CPU, beam 4); one paragraph per original Japanese line. Source file: %s\n\n' % (M, os.path.relpath(path, R))
        + '\n\n'.join(out) + '\n')
    print(json.dumps({'id': sid, 'jp_chars': chars, 'sents': len(items), 'sec': round(dt, 1), 'sec_per_1k_chars': round(dt / chars * 1000, 1)}), flush=True)

if __name__ == '__main__':
    d = {x[0]: x[5] for x in json.load(open(sys.argv[1]))}
    for sid in sys.argv[2:]: run(sid, d[sid])
