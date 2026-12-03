"""Reuse the completed clipper's local vectors/tags; no re-encoding or model inference."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np


def import_existing(bank,config):
    catalog=bank.root/'catalog/clips.csv'
    if not catalog.exists():return dict(imported=0,skipped=0)
    cache={};counts=dict(imported=0,skipped=0)
    assets={a['id']:a for a in bank.assets()}
    with catalog.open() as stream:
        for clip in csv.DictReader(stream):
            bank.reserve(config['reserve_gib'])
            path=(bank.root/clip.get('clip_path','')).resolve()
            row=bank.db.execute('SELECT asset_id FROM files WHERE path=?',(str(path),)).fetchone()
            if not row or row['asset_id'] not in assets:counts['skipped']+=1;continue
            asset=assets[row['asset_id']];name=clip['asset_id']
            if name not in cache:
                base=bank.root/'catalog/shots';matrix_path=base/(name+'.npy');map_path=base/(name+'.map.json');csv_path=base/(name+'.csv')
                if not all(p.exists() for p in [matrix_path,map_path,csv_path]):cache[name]=None
                else:
                    matrix=np.load(matrix_path);ids=json.loads(map_path.read_text())
                    with csv_path.open() as f:features={r['shot_id']:r for r in csv.DictReader(f)}
                    if matrix.shape!=(len(ids),512):raise ValueError('Legacy vector/map dimensions do not match')
                    stamp=hashlib.sha256(matrix_path.read_bytes()+map_path.read_bytes()).hexdigest()
                    cache[name]=(matrix,{sid:i for i,sid in enumerate(ids)},features,stamp)
            cached=cache[name]
            if not cached or clip['clip_id'] not in cached[1]:counts['skipped']+=1;continue
            matrix,positions,features,stamp=cached;feature=features.get(clip['clip_id'])
            preview=bank.root/clip.get('preview','')
            if not feature or not preview.is_file():counts['skipped']+=1;continue
            bank.plan(asset,config);shots=bank.rows(asset['id'])
            if len(shots)!=1:counts['skipped']+=1;continue
            shot=shots[0]
            if not shot['embedding']:
                vector=np.asarray(matrix[positions[clip['clip_id']]],dtype='<f4');vector/=max(float(np.linalg.norm(vector)),1e-9)
                tags={'characters':json.loads(feature.get('characters') or '{}'),'objects':json.loads(feature.get('objects') or '{}'),'_imported_from':clip['clip_id']}
                text={'no':'no_detected','yes':'suspected','unsure':'uncertain'}.get(feature.get('subs'),'unknown')
                bank.db.execute('UPDATE shots SET analysis_key=?,embedding=?,tags=?,text_state=?,motion=?,sharpness=?,black=?,preview=? WHERE id=?',
                    ('legacy:'+stamp,vector.tobytes(),json.dumps(tags),text,float(feature.get('motion') or 0),
                     float(feature.get('sharpness') or 0),float(feature.get('black') or 0),bank.relative(preview),shot['id']))
                bank.db.commit()
            bank.link_prepared(asset,bank.rows(asset['id'])[0]);counts['imported']+=1
    return counts
