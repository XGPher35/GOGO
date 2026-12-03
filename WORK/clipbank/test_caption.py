"""Local-model worker plumbing tests with synthetic footage; never label real clips."""
import base64
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import Bank,digest
from cli import parser,find
from caption import Ollama,caption_bank,validate,sample_images

RESULT=dict(title='Red color test scene',description='A red screen in a synthetic test video.',action='Static image',
            setting='Synthetic frame',characters=[],tags=['red','test'],uncertainty='')
CONFIG=dict(version=1,scene_fps=12,min_seconds=.3,max_seconds=3,threshold=.2,guard=.09,samples=2,reserve_gib=0)

class FakeOllama:
    def __init__(self):self.calls=[];self.digest='test-model-digest';self.result=RESULT;self.raw=None
    def installed(self,model):return self.digest
    def request(self,path,payload=None):
        self.calls.append((path,payload))
        return dict(done=True,done_reason='stop',message={'content':self.raw if self.raw is not None else json.dumps(self.result)})

class CaptionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.video=self.root/'library/sources/youtube/test.mp4';self.video.parent.mkdir(parents=True)
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=red:s=320x180:r=24:d=2',
                        '-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(self.video)],check=True)
        self.bank=Bank(self.root);self.bank.scan();self.asset=self.bank.assets()[0];self.bank.plan(self.asset,CONFIG)
        self.shot=self.bank.rows(self.asset['id'])[0]
        preview=self.bank.folder/'previews/test.jpg';preview.write_bytes(base64.b64decode(sample_images(self.video,0,1,1)[0]))
        self.bank.db.execute("UPDATE shots SET embedding=?,text_state='no_detected',preview=? WHERE id=?",(bytes(2048),self.bank.relative(preview),self.shot['id']));self.bank.db.commit()
        self.shot=self.bank.rows(self.asset['id'])[0]
        self.bank.encode(self.asset,self.shot,encoder='libx264',reserve_gib=0,budget_gib=1)
        self.args=parser().parse_args(['--root',str(self.root),'caption','--limit','1','--reserve-gib','0'])
        self.fake=FakeOllama()

    def tearDown(self):self.bank.db.close();self.temp.cleanup()

    def invoke(self):
        with contextlib.redirect_stdout(io.StringIO()):return caption_bank(self.bank,self.args,self.fake)

    def row(self):return self.bank.db.execute('SELECT * FROM shots WHERE id=?',(self.shot['id'],)).fetchone()

    def test_full_source_path_filter_names_the_selected_clip(self):
        self.args.only=str(self.video)
        self.assertEqual(self.invoke(),0)
        self.assertEqual(len(self.fake.calls),1)
        self.assertEqual(self.row()['title'],RESULT['title'])

    def test_unrelated_source_path_does_not_request_a_caption(self):
        self.args.only='/unrelated/source.mp4'
        self.assertEqual(self.invoke(),0)
        self.assertEqual(len(self.fake.calls),0)
        self.assertEqual(self.row()['title'],'')

    def test_model_receives_three_real_images_and_no_human_approval_is_inferred(self):
        self.assertEqual(self.invoke(),0);payload=self.fake.calls[0][1]
        frames=payload['messages'][-1]['images'];self.assertEqual(len(frames),3)
        self.assertTrue(all(base64.b64decode(x).startswith(b'\xff\xd8') for x in frames))
        self.assertEqual(payload['format']['required'],list(RESULT));self.assertFalse(payload['stream'])
        self.assertEqual(self.row()['title'],RESULT['title']);self.assertEqual(self.row()['reviewed'],0)

    def test_cache_and_readable_alias_preserve_media_and_do_not_reencode(self):
        self.invoke();r=self.row();original=self.bank.absolute(r['clip_path']);before=digest(original)
        named=self.bank.absolute(r['named_path']);self.assertIn('red-color-test-scene',named.name)
        self.assertEqual(digest(named),before);self.assertEqual(self.invoke(),0);self.assertEqual(len(self.fake.calls),1)
        self.assertEqual(self.bank.encode(self.asset,self.row(),encoder='libx264',reserve_gib=0,budget_gib=1),'cached')

    def test_names_are_in_csv_and_lexically_searchable(self):
        self.invoke();csv=(self.bank.folder/'clips.csv').read_text();self.assertIn('Red color test scene',csv)
        args=parser().parse_args(['find','red','--lexical']);hits=find(self.bank,args)
        self.assertEqual(hits[0]['title'],RESULT['title']);self.assertIn('synthetic',hits[0]['description'])

    def test_bad_model_json_does_not_fabricate_a_title_or_alias(self):
        self.fake.raw='not JSON';self.assertEqual(self.invoke(),1)
        self.assertEqual(self.row()['title'],'');self.assertEqual(self.row()['named_path'],'');self.assertTrue(self.row()['caption_error'])

    def test_model_update_invalidates_cache_and_old_alias_is_replaced_safely(self):
        self.invoke();old=self.bank.absolute(self.row()['named_path']);self.fake.digest='updated-model'
        self.fake.result=dict(RESULT,title='Updated synthetic test title');self.invoke()
        self.assertEqual(len(self.fake.calls),2);self.assertFalse(old.exists());self.assertTrue(self.bank.absolute(self.row()['named_path']).exists())
        self.assertEqual(len(list((self.bank.folder/'captions').glob(self.shot['id']+'-*.json'))),2)

    def test_cloud_endpoint_and_extra_model_fields_are_rejected(self):
        with self.assertRaises(ValueError):Ollama('https://api.example.com')
        with self.assertRaises(ValueError):validate(dict(RESULT,clip_id='invented'))

if __name__=='__main__':unittest.main()
