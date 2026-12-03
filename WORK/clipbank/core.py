"""Offline, content-addressed footage inventory and reusable shot storage."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import time

VIDEO = {'.mp4', '.mkv', '.mov', '.webm', '.m4v', '.avi'}
GIB = 1024 ** 3
VERSION = 1


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def signature(path):
    st = Path(path).stat()
    return json.dumps([st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns])


def probe(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams',
                        '-of', 'json', str(path)], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr[-600:])
    result = json.loads(p.stdout)
    stream = next(x for x in result['streams'] if x['codec_type'] == 'video')
    rate = stream.get('avg_frame_rate', '0/1').split('/')
    fps = float(rate[0]) / max(float(rate[-1]), 1) if len(rate) == 2 else float(rate[0])
    return dict(duration=float(result.get('format', {}).get('duration') or stream.get('duration') or 0),
                width=stream['width'], height=stream['height'], fps=fps or 30)


def window_ranges(boundaries, duration, minimum=.8, maximum=6, guard=.09):
    """Never join shots across a cut; balance long shots rather than lose tiny tails."""
    if not (0 < minimum <= maximum and guard >= 0 and duration > 0):
        raise ValueError('Invalid duration/window settings')
    points = sorted({0., float(duration)} | {float(x) for x in boundaries if 0 < float(x) < duration})
    result = []
    for a, b in zip(points, points[1:]):
        a, b = a + guard, b - guard
        length = b - a
        if length < minimum:
            continue
        pieces = math.ceil(length / maximum)
        for i in range(pieces):
            lo, hi = a + length*i/pieces, a + length*(i+1)/pieces
            if hi-lo >= minimum:
                result.append((round(lo, 4), round(hi, 4)))
    return result


def legacy_range(asset, duration):
    for file in asset['files']:
        data=json.loads(file['metadata'])
        if data.get('clip_id') and data.get('handle_start') not in ('',None):
            offset=float(data['handle_start'])
            a=max(0,float(data['start'])-offset);b=min(duration,float(data['end'])-offset)
            if 0<=a<b<=duration:return a,b
    return None


def detect(path, meta, log, fps=12, threshold=.32):
    """Low-resolution scene pass; source remains untouched. No proxy copies needed."""
    vf = f"fps={fps},scale=320:-2,select='gt(scene,{threshold})',showinfo"
    command = ['ffmpeg', '-hide_banner', '-threads', '2', '-filter_threads', '1',
               '-i', str(path), '-an', '-vf', vf, '-fps_mode', 'vfr', '-f', 'null', '-']
    with Path(log).open('w') as output:
        p = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=output)
    if p.returncode:
        raise RuntimeError('Scene detection failed; see ' + str(log))
    return [float(x) for x in re.findall(r'pts_time:([0-9.]+)', Path(log).read_text())]


class Bank:
    def __init__(self, root, folder=None):
        self.root = Path(root).resolve()
        self.folder = Path(folder).resolve() if folder else self.root/'library/clips/_bank'
        self.folder.mkdir(parents=True, exist_ok=True)
        for name in ['previews', 'cuts', 'logs']:
            (self.folder/name).mkdir(exist_ok=True)
        self.db = sqlite3.connect(self.folder/'index.sqlite3', timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS assets(
          id TEXT PRIMARY KEY, sha256 TEXT NOT NULL, name TEXT NOT NULL,
          meta TEXT, config TEXT, state TEXT DEFAULT 'new', error TEXT, updated REAL);
        CREATE TABLE IF NOT EXISTS files(
          path TEXT PRIMARY KEY, signature TEXT NOT NULL, asset_id TEXT NOT NULL,
          role TEXT NOT NULL, metadata TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS file_assets ON files(asset_id);
        CREATE TABLE IF NOT EXISTS shots(
          id TEXT PRIMARY KEY, asset_id TEXT NOT NULL, start REAL NOT NULL, end REAL NOT NULL,
          analysis_key TEXT, embedding BLOB, tags TEXT DEFAULT '{}', text_state TEXT DEFAULT 'unknown',
          motion REAL DEFAULT 0, sharpness REAL DEFAULT 0, black REAL DEFAULT 0,
          preview TEXT, clip_path TEXT, clip_signature TEXT, encode_key TEXT,
          encoded_bytes INTEGER DEFAULT 0, reviewed INTEGER DEFAULT 0,
          human_characters TEXT DEFAULT '', human_text TEXT DEFAULT '', error TEXT);
        CREATE INDEX IF NOT EXISTS shot_assets ON shots(asset_id);
        ''')
        existing={r[1] for r in self.db.execute('PRAGMA table_info(shots)')}
        for name in ['title','description','caption_json','caption_key','caption_model','named_path','caption_error']:
            if name not in existing:self.db.execute(f"ALTER TABLE shots ADD COLUMN {name} TEXT DEFAULT ''")
        self.db.commit()

    def relative(self, path):
        try:
            return str(Path(path).resolve().relative_to(self.root))
        except ValueError:
            return str(Path(path).resolve())

    def absolute(self, path):
        return self.root / path

    def reserve(self, minimum_gib=8, needed=0):
        free = shutil.disk_usage(self.folder).free
        if free < minimum_gib*GIB + needed:
            raise BudgetPause(f'{free/GIB:.2f} GiB free; reserve {minimum_gib:g} GiB. Resume later.')
        return free

    def scan(self):
        """Catalog + uncataloged downloads + existing project cuts; exact duplicates share one ID."""
        candidates = {}

        def add(path, role='source', metadata=None):
            path = Path(path).resolve()
            if path.suffix.lower() not in VIDEO or path.is_relative_to(self.folder):
                return
            key = str(path)
            old = candidates.get(key)
            priority = {'prepared': 0, 'source': 1, 'reference': 2}
            if old is None or priority[role] < priority[old[0]]:
                candidates[key] = (role, metadata or {})
            elif old[0]==role and metadata:
                candidates[key]=(role,{**old[1],**metadata})

        asset_csv = self.root/'catalog/assets.csv'
        if asset_csv.exists():
            with asset_csv.open() as stream:
                for row in csv.DictReader(stream):
                    if row.get('kind') != 'video':
                        continue
                    cat = row.get('category', '')
                    role = 'reference' if cat in {'fermi_export','competitor'} else 'prepared' if cat=='project_asset' else 'source'
                    if cat=='research_sample' and any(x in row['path'].lower() for x in ['shorts-audit','dfdaily','competitor']):
                        role='reference'
                    add(self.root/row['path'], role, row)
        source_dir = self.root/'library/sources'
        if source_dir.exists():
            for base, dirs, names in os.walk(source_dir):
                dirs[:] = [x for x in dirs if not x.startswith('.')]
                for name in names:
                    add(Path(base)/name)
        for path in (self.root/'library').glob('*'):
            if path.is_file():
                add(path, 'reference' if any(x in path.name.lower() for x in ['#onepiece','#anime','df daily','shonenaman']) else 'source')
        for project in (self.root/'WORK').glob('remotion_*'):
            for path in (project/'public/video').glob('*'):
                if path.is_file(): add(path, 'prepared')
        clips = self.root/'library/clips'
        if clips.exists():
            for base, dirs, names in os.walk(clips):
                dirs[:] = [x for x in dirs if not x.startswith('.') and (Path(base)/x).resolve()!=self.folder]
                for name in names: add(Path(base)/name, 'prepared')
        clip_csv = self.root/'catalog/clips.csv'
        if clip_csv.exists():
            with clip_csv.open() as stream:
                for row in csv.DictReader(stream):
                    if row.get('clip_path'): add(self.root/row['clip_path'], 'prepared', row)
        counts = dict(paths=len(candidates), added=0, reused=0, missing=0, errors=0)
        inode_cache={}
        for path, (role, metadata) in sorted(candidates.items()):
            p=Path(path)
            if not p.is_file(): counts['missing']+=1;continue
            try:
                sig=signature(p)
                old=self.db.execute('SELECT * FROM files WHERE path=?',(path,)).fetchone()
                if old and old['signature']==sig:
                    aid=old['asset_id'];counts['reused']+=1
                else:
                    sha=inode_cache.get(sig) or digest(p);inode_cache[sig]=sha;aid=sha[:24]
                    self.db.execute('INSERT OR IGNORE INTO assets(id,sha256,name,updated) VALUES(?,?,?,?)',
                                    (aid,sha,p.stem,time.time()))
                    counts['added']+=1
                self.db.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)',
                                (path,sig,aid,role,json.dumps(metadata,ensure_ascii=False)))
            except (OSError,ValueError): counts['errors']+=1
        self.db.commit()
        counts['unique_videos']=self.db.execute('SELECT count(DISTINCT asset_id) FROM files').fetchone()[0]
        (self.folder/'scan.json').write_text(json.dumps(counts,indent=2)+'\n')
        return counts

    def assets(self, references=False, match=None):
        result=[]
        for row in self.db.execute('SELECT * FROM assets'):
            paths=list(self.db.execute('SELECT * FROM files WHERE asset_id=?',(row['id'],)))
            paths.sort(key=lambda p:({'prepared':0,'source':1,'reference':2}[p['role']],len(p['path'])))
            paths=[p for p in paths if Path(p['path']).is_file() and signature(p['path'])==p['signature']]
            if not paths: continue
            if not references and all(p['role']=='reference' for p in paths):continue
            if match and not any(match.lower() in (p['path']+' '+row['id']).lower() for p in paths):continue
            d=dict(row);d['files']=[dict(p) for p in paths];d['path']=paths[0]['path'];d['role']=paths[0]['role'];result.append(d)
        return sorted(result,key=lambda r:(r['role']!='prepared',Path(r['path']).stat().st_size))

    def plan(self, asset, config):
        plan_config={k:v for k,v in config.items() if k not in {'reserve_gib','samples'}}
        key=hashlib.sha256(json.dumps(plan_config,sort_keys=True).encode()).hexdigest()
        meta=json.loads(asset['meta']) if asset['meta'] else probe(asset['path'])
        if meta['duration']<=0:raise ValueError('No usable video duration')
        current=self.db.execute('SELECT config FROM assets WHERE id=?',(asset['id'],)).fetchone()[0]
        active_path=self.folder/'logs'/f'{asset["id"]}-active.json'
        if current==key and active_path.exists():
            return meta,key
        saved_range=legacy_range(asset,meta['duration'])
        if saved_range:
            windows=[saved_range]
        elif asset['role']=='prepared' and meta['duration']<=config['max_seconds']+2:
            windows=[(0.,meta['duration'])]
        else:
            boundaries=detect(asset['path'],meta,self.folder/'logs'/f'{asset["id"]}-scenes.log',
                              config['scene_fps'],config['threshold'])
            windows=window_ranges(boundaries,meta['duration'],config['min_seconds'],config['max_seconds'],config['guard'])
        ids=set()
        for a,b in windows:
            sid=hashlib.sha256(f'{asset["id"]}:{a:.4f}:{b:.4f}'.encode()).hexdigest()[:24];ids.add(sid)
            self.db.execute('INSERT OR IGNORE INTO shots(id,asset_id,start,end) VALUES(?,?,?,?)',(sid,asset['id'],a,b))
        # Previous candidates/outputs remain on disk and in the DB; active windows are marked by this config.
        self.db.execute('UPDATE shots SET analysis_key=NULL WHERE asset_id=? AND id NOT IN ('+
                        ','.join('?'*len(ids))+')' if ids else 'UPDATE shots SET analysis_key=NULL WHERE asset_id=?',
                        (asset['id'],*sorted(ids)))
        active_path.write_text(json.dumps(sorted(ids)))
        self.db.execute('UPDATE assets SET meta=?,config=?,state=?,error=NULL,updated=? WHERE id=?',
                        (json.dumps(meta),key,'planned',time.time(),asset['id']))
        self.db.commit()
        return meta,key

    def rows(self, aid):
        p=self.folder/'logs'/f'{aid}-active.json'
        active=set(json.loads(p.read_text())) if p.exists() else set()
        return [r for r in self.db.execute('SELECT * FROM shots WHERE asset_id=? ORDER BY start',(aid,)) if r['id'] in active]

    def link_prepared(self, asset, shot):
        meta=json.loads(self.db.execute('SELECT meta FROM assets WHERE id=?',(asset['id'],)).fetchone()[0])
        whole=shot['start']==0 and abs(shot['end']-meta['duration'])<=.01
        saved=legacy_range(asset,meta['duration'])
        if asset['role']!='prepared' or not (whole or (saved and abs(shot['start']-saved[0])<.01 and abs(shot['end']-saved[1])<.01)):return False
        if shot['encode_key']=='original' and shot['clip_path']:
            existing=self.absolute(shot['clip_path'])
            if existing.is_file() and signature(existing)==shot['clip_signature']:return True
        source=Path(asset['path']);dest=self.folder/'cuts'/asset['id']/('original'+source.suffix.lower())
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            try:os.link(source,dest)
            except OSError:
                dest=source  # Cross-filesystem references consume no extra copy space.
        if digest(dest)!=asset['sha256']:raise RuntimeError('Prepared-cut hash mismatch')
        self.db.execute('UPDATE shots SET clip_path=?,clip_signature=?,encode_key=?,encoded_bytes=0 WHERE id=?',
                        (self.relative(dest),signature(dest),'original',shot['id']))
        self.db.commit();return True

    def encode(self, asset, shot, *, encoder='hevc_nvenc', reserve_gib=8, budget_gib=5, max_height=0, cq=19):
        key=json.dumps([VERSION,encoder,max_height,cq])
        current=self.db.execute('SELECT * FROM shots WHERE id=?',(shot['id'],)).fetchone()
        if current['clip_path']:
            dest=self.absolute(current['clip_path'])
            if dest.is_file() and signature(dest)==current['clip_signature'] and current['encode_key'] in (key,'original'):
                return 'cached'
        if self.link_prepared(asset,shot):return 'linked'
        if shot['text_state']!='no_detected' or shot['black']>.8:return 'filtered'
        used=self.db.execute('SELECT coalesce(sum(encoded_bytes),0) FROM shots').fetchone()[0]
        free=self.reserve(reserve_gib,4*1024**2)
        allowance=int(min(budget_gib*GIB-used,free-reserve_gib*GIB))
        if allowance<4*1024**2:raise BudgetPause('New-cut output budget reached; increase --budget-gib or resume after adding space.')
        dest=self.folder/'cuts'/asset['id']/(shot['id']+'.mp4');dest.parent.mkdir(exist_ok=True)
        temporary=dest.with_suffix('.partial.mp4')
        vf=[]
        if max_height: vf=['-vf',f'scale=w=-2:h=min(ih\\,{max_height})']
        codec=['-c:v','hevc_nvenc','-preset','p5','-tune','hq','-rc','vbr','-cq',str(cq),'-b:v','0'] if encoder=='hevc_nvenc' else ['-c:v','libx264','-preset','veryfast','-crf',str(cq),'-threads','2']
        cmd=['ffmpeg','-hide_banner','-v','error','-y','-threads','2','-filter_threads','1','-ss',str(shot['start']),'-i',asset['path'],
             '-t',str(shot['end']-shot['start']),'-map','0:v:0','-an',*vf,*codec,'-pix_fmt','yuv420p','-movflags','+faststart','-fs',str(allowance),str(temporary)]
        log=self.folder/'logs'/f'{shot["id"]}-encode.log'
        with log.open('w') as stream:p=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=stream)
        try:
            if p.returncode:raise RuntimeError('Encode failed; '+str(log))
            actual=probe(temporary)
            if abs(actual['duration']-(shot['end']-shot['start']))>.2:
                raise BudgetPause('Cut did not finish within the output budget; partial file not promoted.')
            self.reserve(reserve_gib)
            os.replace(temporary,dest)
        finally:
            if temporary.exists():temporary.unlink()
        self.db.execute('UPDATE shots SET clip_path=?,clip_signature=?,encode_key=?,encoded_bytes=?,error=NULL WHERE id=?',
                        (self.relative(dest),signature(dest),key,dest.stat().st_size,shot['id']))
        self.db.commit();return 'encoded'

    def status(self):
        q=lambda sql:self.db.execute(sql).fetchone()[0]
        return dict(unique_videos=q('SELECT count(*) FROM assets'),paths=q('SELECT count(*) FROM files'),
                    indexed_candidates=q('SELECT count(*) FROM shots WHERE embedding IS NOT NULL'),
                    ready_clips=q('SELECT count(*) FROM shots WHERE clip_path IS NOT NULL'),
                    reviewed=q('SELECT count(*) FROM shots WHERE reviewed=1'),
                    failed_assets=q("SELECT count(*) FROM assets WHERE error IS NOT NULL"),
                    new_cut_gib=round(q('SELECT coalesce(sum(encoded_bytes),0) FROM shots')/GIB,3),
                    free_gib=round(shutil.disk_usage(self.folder).free/GIB,2),bank=str(self.folder))


class BudgetPause(RuntimeError):
    pass


def encoder_probe(encoder):
    result=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=256x256:d=0.1',
                           '-c:v',encoder,'-f','null','-'],capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(f'{encoder} unavailable: {result.stderr[-450:]}. No automatic encoder fallback; use --index-only or explicitly --encoder libx264.')
