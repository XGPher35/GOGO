"""Behavior checks with real FFmpeg footage; no model downloads or paid calls."""
import fcntl
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import Bank,BudgetPause,digest,encoder_probe,window_ranges
from cli import import_review,parser,run_bank
from vision import raw_frames

CONFIG=dict(version=1,scene_fps=12,min_seconds=.3,max_seconds=3,threshold=.2,guard=.09,samples=2,reserve_gib=0)


class ClipBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=tempfile.TemporaryDirectory();cls.video=Path(cls.fixture.name)/'scene.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=red:s=320x180:r=24:d=1.5',
            '-f','lavfi','-i','color=blue:s=320x180:r=24:d=1.5','-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0',
            '-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(cls.video)],check=True)

    @classmethod
    def tearDownClass(cls):cls.fixture.cleanup()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.source=self.root/'library/sources/youtube/two shots.mp4';self.source.parent.mkdir(parents=True);shutil.copy2(self.video,self.source)
        self.bank=Bank(self.root)

    def tearDown(self):self.bank.db.close();self.temp.cleanup()

    def planned(self):
        self.bank.scan();a=self.bank.assets()[0];self.bank.plan(a,CONFIG)
        return a,self.bank.rows(a['id'])

    def test_real_scene_boundaries_and_cached_resume(self):
        a,rows=self.planned();self.assertEqual(len(rows),2)
        self.assertLessEqual(rows[0]['end'],1.5);self.assertGreaterEqual(rows[1]['start'],1.5)
        with patch('core.detect',side_effect=AssertionError('cached detection reran')):
            self.bank.plan(self.bank.assets()[0],dict(CONFIG,reserve_gib=9,samples=1))
        self.assertEqual([r['id'] for r in rows],[r['id'] for r in self.bank.rows(a['id'])])

    def test_duplicate_project_cut_reuses_content_and_promotes_role(self):
        copy=self.root/'WORK/remotion_test/public/video/alias.mp4';copy.parent.mkdir(parents=True);shutil.copy2(self.source,copy)
        summary=self.bank.scan();self.assertEqual(summary['unique_videos'],1)
        a=self.bank.assets()[0];self.assertEqual(a['role'],'prepared');self.bank.plan(a,CONFIG);shot=self.bank.rows(a['id'])[0]
        original=digest(self.source);self.assertTrue(self.bank.link_prepared(a,shot))
        row=self.bank.db.execute('SELECT * FROM shots').fetchone();self.assertEqual(row['encoded_bytes'],0)
        self.assertEqual(digest(self.bank.absolute(row['clip_path'])),original);self.assertEqual(digest(self.source),original)

    def test_changed_source_gets_new_content_identity(self):
        self.bank.scan();first=self.bank.assets()[0]['id'];self.source.write_bytes(self.source.read_bytes()+b'changed')
        self.bank.scan();self.assertNotEqual(self.bank.assets()[0]['id'],first)

    def test_legacy_handle_inpoint_is_preserved_without_reencoding(self):
        folder=self.root/'catalog';folder.mkdir()
        with (folder/'clips.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['clip_id','clip_path','start','end','handle_start']);w.writeheader()
            w.writerow(dict(clip_id='old_shot',clip_path=str(self.source.relative_to(self.root)),start=5,end=6,handle_start=4))
        self.bank.scan();a=self.bank.assets()[0];self.bank.plan(a,CONFIG);shots=self.bank.rows(a['id'])
        self.assertEqual([(r['start'],r['end']) for r in shots],[(1,2)])
        self.assertTrue(self.bank.link_prepared(a,shots[0]));r=self.bank.rows(a['id'])[0]
        self.assertEqual(r['encode_key'],'original');self.assertEqual(digest(self.bank.absolute(r['clip_path'])),digest(self.source))

    def test_ranges_never_join_cuts_or_drop_long_tail(self):
        ranges=window_ranges([.2,2,10],12,minimum=.8,maximum=3,guard=.1)
        self.assertTrue(ranges);self.assertTrue(all(.8<=b-a<=3.001 for a,b in ranges))
        self.assertTrue(all(not(a<x<b) for a,b in ranges for x in [.2,2,10]))
        self.assertAlmostEqual(ranges[-1][1],11.9)

    def test_real_frame_selection_and_order(self):
        frames=list(raw_frames(self.source,{3,24},self.bank.folder/'logs/sample.log',12))
        self.assertEqual([n for n,_ in frames],[3,24]);self.assertEqual(frames[0][1].shape,(180,320,3))
        self.assertGreater(frames[0][1][:,:,0].mean(),frames[0][1][:,:,2].mean())
        self.assertGreater(frames[1][1][:,:,2].mean(),frames[1][1][:,:,0].mean())

    def test_disk_pause_creates_no_partial_cut(self):
        a,rows=self.planned();r=rows[0]
        self.bank.db.execute("UPDATE shots SET text_state='no_detected' WHERE id=?",(r['id'],));self.bank.db.commit();r=self.bank.rows(a['id'])[0]
        with self.assertRaises(BudgetPause):self.bank.encode(a,r,encoder='libx264',reserve_gib=999999)
        self.assertFalse(list((self.bank.folder/'cuts').rglob('*.mp4')))

    def test_real_cut_is_frame_bounded_and_replay_uses_cache(self):
        a,rows=self.planned();r=rows[0];source_hash=digest(self.source)
        self.bank.db.execute("UPDATE shots SET text_state='no_detected' WHERE id=?",(r['id'],));self.bank.db.commit();r=self.bank.rows(a['id'])[0]
        self.assertEqual(self.bank.encode(a,r,encoder='libx264',reserve_gib=0,budget_gib=1),'encoded')
        r=self.bank.rows(a['id'])[0];dest=self.bank.absolute(r['clip_path']);stamp=dest.stat().st_mtime_ns
        self.assertEqual(self.bank.encode(a,r,encoder='libx264',reserve_gib=0,budget_gib=1),'cached')
        self.assertEqual(dest.stat().st_mtime_ns,stamp);self.assertEqual(digest(self.source),source_hash)

    def test_text_warning_does_not_auto_export_or_approve(self):
        a,rows=self.planned();self.bank.db.execute("UPDATE shots SET text_state='suspected' WHERE id=?",(rows[0]['id'],));self.bank.db.commit()
        r=self.bank.rows(a['id'])[0];self.assertEqual(self.bank.encode(a,r,encoder='libx264',reserve_gib=0),'filtered')
        self.assertEqual(r['reviewed'],0)

    def test_bad_review_is_atomic(self):
        a,rows=self.planned();f=self.root/'review.json';f.write_text(json.dumps([{'id':rows[0]['id'],'decision':'keep'},{'id':'missing','decision':'keep'}]))
        with self.assertRaises(ValueError):import_review(self.bank,f)
        self.assertTrue(all(r['reviewed']==0 for r in self.bank.rows(a['id'])))

    def test_cli_lock_blocks_duplicate_writer(self):
        with (self.bank.folder/'job.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            result=subprocess.run([sys.executable,str(Path(__file__).with_name('cli.py')),'--root',str(self.root),'scan'],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0);self.assertIn('Another clip-bank job',result.stderr)

    def test_encoder_failure_has_no_automatic_fallback(self):
        with self.assertRaisesRegex(RuntimeError,'No automatic encoder fallback'):encoder_probe('missing_test_encoder')

    def test_all_sources_index_before_encode_budget_pause(self):
        other=self.source.with_name('second.mp4');other.write_bytes(self.source.read_bytes()+b'valid_trailing_marker')
        class FakeFeatures:
            def __init__(self,*args):pass
            def analyze(self,bank,asset,config,limit=0):
                rows=bank.rows(asset['id'])
                for row in rows:
                    bank.db.execute("UPDATE shots SET embedding=?,text_state='no_detected' WHERE id=?",(bytes(512*4),row['id']))
                bank.db.commit();return len(rows)
        args=parser().parse_args(['--root',str(self.root),'run','--encoder','libx264','--reserve-gib','0','--budget-gib','.000001'])
        with patch('vision.Engine',FakeFeatures):
            with self.assertRaises(BudgetPause):run_bank(self.bank,args)
        self.assertEqual(self.bank.db.execute('SELECT count(*) FROM assets WHERE state="indexed"').fetchone()[0],2)
        self.assertEqual(self.bank.db.execute('SELECT count(*) FROM shots WHERE embedding IS NOT NULL').fetchone()[0],4)


if __name__=='__main__':unittest.main()
