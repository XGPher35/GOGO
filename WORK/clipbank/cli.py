#!/usr/bin/env python3
"""Central clip bank: scan, run, find, review, and resume without per-video AI chats."""
from __future__ import annotations
import argparse
import csv
import fcntl
import html
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote

from core import Bank, BudgetPause, VERSION, encoder_probe


def emit(**values):
    print(json.dumps(values,ensure_ascii=False),flush=True)


def active_rows(bank):
    valid={}
    for row in bank.db.execute('SELECT * FROM shots WHERE embedding IS NOT NULL AND reviewed>=0'):
        if row['asset_id'] not in valid:
            p=bank.folder/'logs'/f'{row["asset_id"]}-active.json'
            valid[row['asset_id']]=set(json.loads(p.read_text())) if p.exists() else set()
        if row['id'] in valid[row['asset_id']]:yield row


def find(bank,args):
    import numpy as np
    vector=None
    if not args.lexical:
        from vision import text_vector
        vector=text_vector(bank.root,args.query)
    tokens=set(re.findall(r'\w+',args.query.lower()))
    source_cache={};found=[]
    for row in active_rows(bank):
        if row['end']-row['start']<args.min_seconds:continue
        aid=row['asset_id']
        if aid not in source_cache:
            asset=dict(bank.db.execute('SELECT * FROM assets WHERE id=?',(aid,)).fetchone())
            files=[dict(f) for f in bank.db.execute('SELECT * FROM files WHERE asset_id=?',(aid,))]
            asset['files']=files;source_cache[aid]=asset
        asset=source_cache[aid];meta=' '.join(f['path']+' '+f['metadata'] for f in asset['files'])
        if not args.include_references and asset['files'] and all(f['role']=='reference' for f in asset['files']):continue
        path=bank.absolute(row['clip_path']) if row['clip_path'] else None
        ready=bool(path and path.is_file())
        if args.ready_only and not ready:continue
        if args.no_text and (row['human_text'] or row['text_state']) not in {'clear','no_detected'}:continue
        if row['black']>.9:continue
        tags=json.loads(row['tags']);text=(asset['name']+' '+meta+' '+json.dumps(tags)+' '+row['human_characters']+' '+row['title']+' '+row['description']).lower().replace('_',' ')
        if args.character and args.character.lower().replace('_',' ') not in text:continue
        lexical=len(tokens & set(re.findall(r'\w+',text)))/max(1,len(tokens))
        semantic=float(np.frombuffer(row['embedding'],dtype='<f4')@vector) if vector is not None else 0
        if args.lexical and lexical==0:continue
        hook=min(.08,row['motion']*.35) if args.hooks else 0
        score=semantic+.12*lexical+hook
        found.append(dict(clip_id=row['id'],title=row['title'],description=row['description'],caption_model=row['caption_model'],named_path=row['named_path'],asset_id=aid,score=round(score,5),
            start=round(row['start'],3),end=round(row['end'],3),seconds=round(row['end']-row['start'],3),
            source=next((f['path'] for f in asset['files'] if Path(f['path']).is_file()),None),
            clip_path=str(path) if ready else None,clip_in=row['start'] if row['encode_key']=='original' else 0,
            clip_out=row['end'] if row['encode_key']=='original' else row['end']-row['start'],preview=str(bank.absolute(row['preview'])),
            text_state=row['human_text'] or row['text_state'],reviewed=bool(row['reviewed']),
            candidate_characters=list(tags.get('characters',{})),human_characters=row['human_characters'],
            score_type='lexical' if args.lexical else 'CLIP cosine + small lexical/motion boosts'))
    return sorted(found,key=lambda r:(-r['score'],r['clip_id']))[:args.top]


def export_csv(bank):
    dest=bank.folder/'clips.csv'
    with dest.open('w',newline='') as stream:
        fields=['title','description','caption_model','named_path','clip_id','asset_id','source','start','end','seconds','clip_path','clip_in','clip_out','preview','text_state','characters','reviewed']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in active_rows(bank):
            source=bank.db.execute('SELECT path FROM files WHERE asset_id=? ORDER BY length(path) LIMIT 1',(row['asset_id'],)).fetchone()
            writer.writerow(dict(title=row['title'],description=row['description'],caption_model=row['caption_model'],named_path=row['named_path'],clip_id=row['id'],asset_id=row['asset_id'],source=source[0] if source else '',
                start=row['start'],end=row['end'],seconds=row['end']-row['start'],clip_path=row['clip_path'] or '',
                clip_in=row['start'] if row['encode_key']=='original' else 0,clip_out=row['end'] if row['encode_key']=='original' else row['end']-row['start'],
                preview=row['preview'],text_state=row['human_text'] or row['text_state'],
                characters=row['human_characters'] or json.dumps(json.loads(row['tags']).get('characters',{})),reviewed=row['reviewed']))
    return dest


def review_page(bank,rows):
    dest=bank.folder/'review.html';cards=[]
    def url(path):return quote(os.path.relpath(path,dest.parent),safe='/')
    for row in rows:
        media=row['clip_path'] or row['source']
        start,end=(row['clip_in'],row['clip_out']) if row['clip_path'] else (row['start'],row['end'])
        video='<video controls preload="none" src="'+html.escape(url(media)+f'#t={start},{end}')+'"></video>' if media else ''
        cards.append('<article data-id="'+row['clip_id']+'"><h2>'+html.escape(row.get('title') or row['clip_id'])+'</h2><p>'+html.escape(row.get('description',''))+'</p><img loading="lazy" src="'+html.escape(url(row['preview']))+'">'+video+
            '<p>'+html.escape(f'{row["clip_id"]} · {row["start"]:.2f}–{row["end"]:.2f}s · text: {row["text_state"]}')+'</p>'+
            '<button onclick="mark(this,\'keep\')">Keep</button><button onclick="mark(this,\'drop\')">Drop</button></article>')
    dest.write_text('''<!doctype html><meta charset="utf-8"><title>Reusable clip bank</title>
<style>body{background:#17191d;color:#eee;font:16px system-ui;margin:25px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}article{background:#282c33;padding:12px}img,video{width:100%;max-height:210px;object-fit:contain}button{padding:9px;margin:5px}p{overflow-wrap:anywhere}</style>
<h1>Clip review</h1><p>Play a candidate before keeping it. Machine character/text labels are suggestions, not approval. Download decisions, then run: bash WORK/clipbank.sh import-review FILE.json</p>
<button onclick="save()">Download decisions</button><main>'''+''.join(cards)+'''</main>
<script>const decisions={};function mark(button,decision){const a=button.closest('article');decisions[a.dataset.id]={id:a.dataset.id,decision};a.style.outline=decision==='keep'?'3px solid #77cf9f':'3px solid #df7181'}function save(){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(Object.values(decisions),null,2)],{type:'application/json'}));a.download='clipbank_decisions.json';a.click();URL.revokeObjectURL(a.href)}</script>''')
    return dest


def import_review(bank,path):
    items=json.loads(Path(path).read_text())
    if not isinstance(items,list):raise ValueError('Review file must contain a list')
    seen=set()
    for item in items:
        if item.get('id') in seen or item.get('decision') not in {'keep','drop'}:raise ValueError('Invalid/duplicate review decision')
        if not bank.db.execute('SELECT 1 FROM shots WHERE id=?',(item['id'],)).fetchone():raise ValueError('Unknown shot in review')
        if item.get('text','') not in {'','clear','present','uncertain'}:raise ValueError('Invalid text decision')
        seen.add(item['id'])
    with bank.db:
        for item in items:
            bank.db.execute('UPDATE shots SET reviewed=?,human_characters=?,human_text=? WHERE id=?',
                            (1 if item['decision']=='keep' else -1,item.get('characters',''),item.get('text',''),item['id']))
    return len(items)


def run_bank(bank,args):
    from vision import Engine
    emit(stage='scan',**bank.scan())
    bank.reserve(args.reserve_gib)
    if not args.index_only:encoder_probe(args.encoder)
    config=dict(version=VERSION,scene_fps=args.scene_fps,min_seconds=args.min_seconds,max_seconds=args.max_seconds,
                threshold=args.threshold,guard=args.guard,samples=args.samples,reserve_gib=args.reserve_gib)
    if not args.only:
        from legacy_import import import_existing
        emit(stage='reuse_existing_analysis',**import_existing(bank,config))
    assets=bank.assets(args.include_references,args.only)
    engine=Engine(bank.root,args.characters) if assets else None
    counts=dict(assets_attempted=0,assets_done=0,newly_indexed=0,encoded=0,linked=0,cached=0,filtered=0,failed=0)
    prepared=[]
    started=time.monotonic()
    for asset in assets:
        if args.limit_assets and counts['assets_attempted']>=args.limit_assets:break
        counts['assets_attempted']+=1
        try:
            bank.reserve(args.reserve_gib)
            meta,key=bank.plan(asset,config)
            counts['newly_indexed']+=engine.analyze(bank,asset,config,limit=args.limit_shots)
            for shot in bank.rows(asset['id']):
                if not shot['embedding']:continue
                if bank.link_prepared(asset,shot):counts['cached' if shot['clip_path'] else 'linked']+=1
            incomplete=any(r['embedding'] is None for r in bank.rows(asset['id']))
            bank.db.execute('UPDATE assets SET state=?,error=NULL,updated=? WHERE id=?',('partial' if incomplete else 'indexed',time.time(),asset['id']));bank.db.commit()
            counts['assets_done']+=1
            prepared.append(asset)
            emit(asset=asset['id'],name=Path(asset['path']).name,shots=len(bank.rows(asset['id'])),status='partial' if incomplete else 'done')
        except BudgetPause:
            export_csv(bank);raise
        except Exception as error:
            bank.db.execute('UPDATE assets SET state=?,error=?,updated=? WHERE id=?',('failed',str(error)[:1500],time.time(),asset['id']));bank.db.commit()
            counts['failed']+=1
            emit(asset=asset['id'],status='failed',error=str(error)[:350])
            if args.fail_fast:raise
    # Finish searchable indexing first: the encode budget must not hide later sources.
    del engine
    import gc
    gc.collect()
    if not args.index_only:
        for asset in prepared:
            try:
                for shot in bank.rows(asset['id']):
                    if not shot['embedding'] or shot['encode_key']=='original':continue
                    result=bank.encode(asset,shot,encoder=args.encoder,reserve_gib=args.reserve_gib,
                                       budget_gib=args.budget_gib,max_height=args.max_height,cq=args.cq)
                    counts[result]+=1
                emit(asset=asset['id'],stage='materialize',status='done')
            except BudgetPause:
                export_csv(bank);raise
            except Exception as error:
                bank.db.execute('UPDATE assets SET state=?,error=? WHERE id=?',('encode_failed',str(error)[:1500],asset['id']));bank.db.commit()
                counts['failed']+=1;emit(asset=asset['id'],stage='materialize',status='failed',error=str(error)[:350])
                if args.fail_fast:raise
    export_csv(bank)
    summary=dict(status='PASS' if not counts['failed'] else 'PARTIAL',**counts,seconds=round(time.monotonic()-started,2),
                 scope='limited' if args.only or args.limit_assets or args.limit_shots else 'all eligible sources',
                 paid_api_calls=0,automatic_downloads=0,**bank.status())
    (bank.folder/'last_run.json').write_text(json.dumps(summary,indent=2)+'\n');emit(**summary)
    return 1 if counts['failed'] else 0


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument('--bank',type=Path,help='Default: library/clips/_bank')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('scan');sub.add_parser('status');sub.add_parser('export')
    collect=sub.add_parser('collect');collect.add_argument('--reserve-gib',type=float,default=8)
    cap=sub.add_parser('caption',help='Local Ollama generates clip titles/descriptions; default five new clips')
    cap.add_argument('--model',default='qwen3-vl:2b-instruct');cap.add_argument('--ollama-url',default='http://127.0.0.1:11434')
    cap.add_argument('--limit',type=int,default=5,help='Maximum new model requests; 0 processes all remaining clips')
    cap.add_argument('--frames',type=int,choices=[1,2,3,4],default=3);cap.add_argument('--timeout',type=int,default=300)
    cap.add_argument('--reserve-gib',type=float,default=8);cap.add_argument('--only');cap.add_argument('--force',action='store_true')
    cap.add_argument('--include-candidates',action='store_true');cap.add_argument('--fail-fast',action='store_true')
    run=sub.add_parser('run');run.add_argument('--index-only',action='store_true')
    run.add_argument('--only',help='Match a source path, filename or content ID')
    run.add_argument('--limit-assets',type=int,default=0);run.add_argument('--limit-shots',type=int,default=0)
    run.add_argument('--include-references',action='store_true');run.add_argument('--characters',action='store_true',help='Optional slower cached WD anime tagger; labels remain candidates')
    run.add_argument('--encoder',choices=['hevc_nvenc','libx264'],default='hevc_nvenc')
    run.add_argument('--max-height',type=int,default=0,help='0 preserves native resolution; optional storage-saving cap')
    run.add_argument('--cq',type=int,default=19);run.add_argument('--budget-gib',type=float,default=5)
    run.add_argument('--reserve-gib',type=float,default=8)
    run.add_argument('--scene-fps',type=float,default=12);run.add_argument('--threshold',type=float,default=.3)
    run.add_argument('--min-seconds',type=float,default=.8);run.add_argument('--max-seconds',type=float,default=6)
    run.add_argument('--guard',type=float,default=.09);run.add_argument('--samples',type=int,choices=[1,2],default=2)
    run.add_argument('--fail-fast',action='store_true')
    for command in ['find','review']:
        q=sub.add_parser(command);q.add_argument('query');q.add_argument('--top',type=int,default=10 if command=='find' else 60)
        q.add_argument('--lexical',action='store_true');q.add_argument('--ready-only',action='store_true')
        q.add_argument('--no-text',action='store_true');q.add_argument('--char',dest='character')
        q.add_argument('--hooks',action='store_true');q.add_argument('--include-references',action='store_true')
        q.add_argument('--min-seconds',type=float,default=.8)
    review=sub.add_parser('import-review');review.add_argument('file',type=Path)
    return p


def main(argv=None):
    args=parser().parse_args(argv);root=args.root.resolve();folder=args.bank.resolve() if args.bank else root/'library/clips/_bank'
    if args.command=='run' and not (0<=args.reserve_gib and 0<args.budget_gib and 0<args.min_seconds<=args.max_seconds
                                    and 1<=args.scene_fps<=60 and 0<args.threshold<1 and args.guard>=0 and args.max_height>=0
                                    and args.limit_assets>=0 and args.limit_shots>=0):
        raise SystemExit('Invalid clip, scene, limit or disk-budget settings.')
    folder.mkdir(parents=True,exist_ok=True);(folder/'logs').mkdir(exist_ok=True)
    lock=(folder/'job.lock').open('a')
    if args.command in {'scan','run','collect','caption','import-review'}:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('Another clip-bank job is running; status/find remain available.')
    bank=Bank(root,folder)
    try:
        if args.command=='scan':emit(**bank.scan())
        elif args.command=='collect':
            from legacy_import import import_existing
            emit(stage='scan',**bank.scan())
            config=dict(version=VERSION,scene_fps=12,min_seconds=.8,max_seconds=6,threshold=.3,guard=.09,samples=2,reserve_gib=args.reserve_gib)
            emit(stage='reuse_existing_analysis',**import_existing(bank,config))
            export_csv(bank);emit(**bank.status())
        elif args.command=='status':emit(**bank.status())
        elif args.command=='run':return run_bank(bank,args)
        elif args.command=='caption':
            from caption import caption_bank
            if args.limit<0 or args.timeout<=0 or args.reserve_gib<0:raise ValueError('Invalid caption limit/timeout/reserve')
            return caption_bank(bank,args)
        elif args.command=='find':
            for row in find(bank,args):print(json.dumps(row,ensure_ascii=False))
        elif args.command=='review':emit(review=str(review_page(bank,find(bank,args))))
        elif args.command=='export':emit(csv=str(export_csv(bank)))
        elif args.command=='import-review':emit(imported=import_review(bank,args.file))
    except BudgetPause as error:
        emit(status='PAUSED_DISK',reason=str(error),resume='Repeat the same command; completed work is cached.')
        return 2
    except Exception as error:
        import traceback
        log=folder/'logs/job-error.log';log.write_text(traceback.format_exc())
        emit(status='BLOCKED',error=str(error)[:600],log=str(log))
        return 1
    finally:bank.db.close();lock.close()
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except KeyboardInterrupt:raise SystemExit('Interrupted safely. Repeat the same command to resume.')
