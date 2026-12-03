"""One persistent, offline CLIP session; tiny frame samples, no language-model calls."""
from __future__ import annotations
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

os.environ.setdefault('HF_HUB_OFFLINE','1')
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[name]='2'

import cv2
import numpy as np
from PIL import Image
cv2.setNumThreads(2)


def legacy(root):
    path=Path(root)/'WORK/pipeline/05_clips'
    sys.path.insert(0,str(path))
    import common
    return common


def subtitle_detector(root):
    path=Path(root)/'WORK/storage'
    sys.path.insert(0,str(path))
    spec=importlib.util.spec_from_file_location('bank_subtitles',path/'subs.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.line_score


def raw_frames(path, wanted, log, fps=12):
    """Read only requested frame numbers from one sequential FFmpeg decode."""
    if not wanted:return
    expression='+'.join(f'eq(n\\,{n})' for n in sorted(wanted))
    script=Path(log).with_suffix('.filter')
    script.write_text(f'fps={fps},select={expression},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2')
    cmd=['ffmpeg','-hide_banner','-v','error','-threads','2','-filter_threads','1','-i',str(path),'-an',
         '-filter_script:v',str(script),'-fps_mode','vfr','-f','rawvideo','-pix_fmt','rgb24','-']
    with Path(log).open('w') as errors:
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=errors)
        try:
            for frame in sorted(wanted):
                data=proc.stdout.read(320*180*3)
                if len(data)!=320*180*3:raise RuntimeError(f'Video ended before sampled frame {frame}; see {log}')
                yield frame,np.frombuffer(data,np.uint8).reshape(180,320,3).copy()
            if proc.wait():raise RuntimeError('Frame decoding failed; '+str(log))
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close()
            script.unlink(missing_ok=True)


class Engine:
    def __init__(self,root,tagger=False):
        self.common=legacy(root)
        self.clip=self.common.Clip('vision')
        self.line_score=subtitle_detector(root)
        self.tagger=None
        self.root=Path(root)
        if tagger:
            model=self.common.LOCAL/'wd-swinv2-tagger-v3/model.onnx'
            if not model.exists():raise RuntimeError('Cached WD tagger missing; no automatic download.')
            self.tagger=self.common.session(model)
            self.labels=self.common.readcsv(model.with_name('selected_tags.csv'))
        paths=[self.clip.path/'model.onnx']
        self.key=hashlib.sha256(json.dumps([(str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths]).encode()).hexdigest()
        self.tag_key=hashlib.sha256(str(model).encode()+str(model.stat().st_mtime_ns).encode()).hexdigest() if tagger else None

    def tags(self,image):
        if self.tagger is None:return {}
        size=self.tagger.get_inputs()[0].shape[1]
        im=Image.fromarray(image);w,h=im.size;side=max(w,h);square=Image.new('RGB',(side,side),'white');square.paste(im,((side-w)//2,(side-h)//2))
        data=np.asarray(square.resize((size,size)),np.float32)[:,:,::-1].copy()[None]
        values=self.tagger.run(None,{self.tagger.get_inputs()[0].name:data})[0][0]
        ranked=np.argsort(-values)
        result={'_model_key':self.tag_key}
        for category,name,threshold in [('4','characters',.5),('0','objects',.4)]:
            result[name]=dict([(self.labels[k]['name'],round(float(values[k]),4)) for k in ranked
                              if self.labels[k]['category']==category and values[k]>=threshold][:20])
        return result

    def analyze(self,bank,asset,config,limit=0):
        feature_config={k:v for k,v in config.items() if k!='reserve_gib'}
        analysis_key=hashlib.sha256((self.key+json.dumps(feature_config,sort_keys=True)).encode()).hexdigest()
        todo=[r for r in bank.rows(asset['id']) if (r['analysis_key']!=analysis_key and not (r['embedding'] and (r['analysis_key'] or '').startswith('legacy:'))) or not r['preview'] or not bank.absolute(r['preview']).is_file()
              or (self.tagger is not None and json.loads(r['tags']).get('_model_key')!=self.tag_key)]
        if limit:todo=todo[:limit]
        if not todo:return 0
        wanted={};target={};fps=config['scene_fps']
        for row in todo:
            points=[]
            for fraction in ([.5] if config['samples']==1 else [.3,.7]):
                t=row['start']+(row['end']-row['start'])*fraction
                n=max(0,int(t*fps));points.append(n);wanted.setdefault(n,[]).append(row['id'])
            target[row['id']]=sorted(set(points))
        rows={r['id']:r for r in todo};pending={};completed=0
        folder=bank.folder/'previews'/asset['id'];folder.mkdir(parents=True,exist_ok=True)
        for n,image in raw_frames(asset['path'],wanted,bank.folder/'logs'/f'{asset["id"]}-frames.log',fps):
            for sid in wanted[n]:pending.setdefault(sid,{})[n]=image
            ready=[sid for sid in wanted[n] if all(k in pending[sid] for k in target[sid])]
            for sid in sorted(set(ready)):
                bank.reserve(config['reserve_gib'])
                images=[pending[sid][k] for k in target[sid]]
                if rows[sid]['embedding'] and (rows[sid]['analysis_key']==analysis_key or (rows[sid]['analysis_key'] or '').startswith('legacy:')):
                    mean=np.frombuffer(rows[sid]['embedding'],dtype='<f4')
                else:
                    vectors=self.clip.images([Image.fromarray(x) for x in images])
                    mean=vectors.mean(axis=0);mean/=max(float(np.linalg.norm(mean)),1e-9)
                grays=[cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in images]
                labels=[self.line_score(g[int(g.shape[0]*.7):],g.shape[0])[0] for g in grays]
                text='suspected' if 'yes' in labels else 'uncertain' if 'unsure' in labels else 'no_detected'
                sharp=float(np.mean([cv2.Laplacian(g,cv2.CV_64F).var() for g in grays]))
                motion=float(np.mean([cv2.absdiff(grays[i],grays[i+1]).mean()/255 for i in range(len(grays)-1)])) if len(grays)>1 else 0
                black=float(max(np.mean(g<16) for g in grays))
                tags=self.tags(images[len(images)//2]) if self.tagger is not None else json.loads(rows[sid]['tags'])
                preview=folder/(sid+'.jpg')
                Image.fromarray(images[len(images)//2]).save(preview,quality=82)
                bank.db.execute('UPDATE shots SET analysis_key=?,embedding=?,tags=?,text_state=?,motion=?,sharpness=?,black=?,preview=?,error=NULL WHERE id=?',
                                (analysis_key,mean.astype('<f4').tobytes(),json.dumps(tags),text,motion,sharp,black,bank.relative(preview),sid))
                bank.db.commit();completed+=1;del pending[sid]
        self.clip.image_cache.clear();gc.collect()
        return completed


def text_vector(root,query):
    model=legacy(root).Clip('text')
    return model.text([query])[0]
