"""Small complete-course resume/adverse controls; no actual frame or native job."""
from pathlib import Path
import copy,json,tempfile,unittest,math
from unittest.mock import patch
import numpy as np
import manifold3d as mf
import frame_native_feature_courses_v3 as old
import frame_native_feature_courses_v4 as m
from test_frame_native_feature_courses import vf,box,paths,OPT


def clean(x):
    if isinstance(x,dict):return {k:clean(v)for k,v in x.items()if k not in ['diagnostic_arrays']}
    if isinstance(x,list):return [clean(v)for v in x]
    return x


class ResumableCourses(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        # Missing terminal course4, source/component loss, void obstruction,
        # source-only empty logical course and a command straddling courses2/3.
        self.source=vf(box([-2,-1,0],[4,2,4])-box([-.3,-1,0],[.6,2,4]))
        self.a=paths([[[-2,0],[-.4,0]],[[-2,0],[2,0]]],tops=[1.,3.],heights=[1.,2.],widths=[.5,.8])
        self.querydefs=[('whole','positive',self.source),('slot','negative',vf(box([-.3,-1,0],[.6,2,3]))),('remote','positive',vf(box([8,8,8],[1,1,1]))),('empty','negative',vf(mf.Manifold()))]
    def run_at(self,name,**kwargs):
        d=self.root/name;qs=[]
        for name,kind,q in self.querydefs:
            def sink(label,v,f,name=name):return m.raw_artifact(d/'raw',name+'-'+label,v,f)
            qs.append(dict(id=name,kind=kind,vf=q,residual_sink=sink))
        return m.measure_batch_checkpointed(self.source,self.source,qs,self.a,OPT,output=d/'checkpoint',storage_root=d,input_identity={'fixed':'small-control'},**kwargs)
    def test_interrupted_resume_matches_uninterrupted_complete_inventory(self):
        x,common=self.run_at('whole')
        with self.assertRaises(m.CheckpointStop):self.run_at('resumed',stop_after_courses=2)
        checkpoint=self.root/'resumed/checkpoint';c=json.loads((checkpoint/'CURRENT.json').read_text());self.assertEqual(c['completed_course'],1)
        with patch.object(m,'native_course',wraps=m.native_course)as calls:y,other=self.run_at('resumed')
        self.assertEqual(calls.call_count,2);self.assertEqual(clean(x),clean(y));self.assertEqual(common,other)
        self.assertEqual([z['top']for z in y[0]['all_course_rows']],[1.,2.,3.,4.]);self.assertEqual(y[2]['all_course_rows'],[]);self.assertEqual(y[3]['all_course_rows'],[])
        self.assertEqual(common['whole_course_inputs'][1]['intersecting_complete_command_indices'],[1]);self.assertEqual(common['whole_course_inputs'][2]['intersecting_complete_command_indices'],[1])
        self.assertTrue(any(z['signal']=='WHOLE_EXPECTED_COURSE_STOCK_ABSENT'for z in y[0]['functional_fault_or_hold_signals']))
        self.assertEqual(len(list(checkpoint.glob('accumulator-*'))),1)
        with patch.object(m,'native_course',side_effect=AssertionError('completed course replay')):again,_=self.run_at('resumed')
        self.assertEqual(clean(y),clean(again))
    def test_v3_semantics_small_control(self):
        qs=[dict(id=n,kind=k,vf=q)for n,k,q in self.querydefs];expected,shared=old.measure_batch(self.source,self.source,qs,self.a,OPT,compact_shared=True)
        actual,other=self.run_at('current')
        def compare(a,b):
            if isinstance(a,float)and isinstance(b,float):
                if math.isfinite(a)and math.isfinite(b):self.assertAlmostEqual(a,b,delta=1e-12)
                else:self.assertEqual(a,b)
            elif isinstance(a,dict):
                self.assertEqual(set(a),set(b))
                for key in a:compare(a[key],b[key])
            elif isinstance(a,list):
                self.assertEqual(len(a),len(b))
                for x,y in zip(a,b):compare(x,y)
            else:self.assertEqual(a,b)
        compare(clean(actual),clean(expected));self.assertEqual(other,shared)
    def test_all_query_empty_course_committed(self):
        self.querydefs=[self.querydefs[2],self.querydefs[3]]
        with self.assertRaises(m.CheckpointStop):self.run_at('empty',stop_after_courses=2)
        with patch.object(m,'native_course',side_effect=AssertionError('empty course native construction')):r,s=self.run_at('empty')
        self.assertEqual(s['whole_course_inputs'],[]);self.assertEqual([x['all_course_rows']for x in r],[[],[]]);self.assertEqual(json.loads((self.root/'empty/checkpoint/CURRENT.json').read_text())['completed_course'],3)
    def test_changed_full_command_option_or_query_rejected(self):
        for field in ['command','option','query','helper','runtime']:
            with self.subTest(field=field):
                name=field
                with self.assertRaises(m.CheckpointStop):self.run_at(name,stop_after_courses=1)
                olda=self.a.copy();oldd=self.querydefs
                try:
                    if field=='command':self.a={**self.a,'width':self.a['width']+.01}
                    if field=='query':self.querydefs=self.querydefs[:-1]
                    if field=='option':
                        with patch.dict(OPT,quadrant_segments=10),self.assertRaises(m.MeasurementError):self.run_at(name)
                    elif field=='runtime':
                        with patch.object(m.sys,'version','changed runtime'),self.assertRaises(m.MeasurementError):self.run_at(name)
                    elif field=='helper':
                        real=m.binding
                        def altered(p):
                            row=real(p)
                            if Path(p).resolve()==Path(old.__file__).resolve():row['sha256']='0'*64
                            return row
                        with patch.object(m,'binding',side_effect=altered),self.assertRaises(m.MeasurementError):self.run_at(name)
                    else:
                        with self.assertRaises(m.MeasurementError):self.run_at(name)
                finally:self.a=olda;self.querydefs=oldd
    def test_missing_raw_and_corrupt_accumulator_rejected(self):
        for what in ['raw','accumulator','course']:
            with self.subTest(what=what):
                with self.assertRaises(m.CheckpointStop):self.run_at(what,stop_after_courses=1)
                d=self.root/what
                target=next((d/'raw').glob('*.npz'))if what=='raw'else next((d/'checkpoint').glob('accumulator-*/*.npz'))if what=='accumulator'else next((d/'checkpoint/courses').glob('*.gz'))
                target.write_bytes(b'corrupt')
                with self.assertRaises(m.MeasurementError):self.run_at(what)
    def test_budget_failure_retains_complete_checkpoint(self):
        with self.assertRaises(m.MeasurementError):self.run_at('budget',max_storage_bytes=1)
        c=json.loads((self.root/'budget/checkpoint/CURRENT.json').read_text());self.assertEqual(c['completed_course'],0)
        # Resource budget is outside measurement identity and can be raised by a
        # caller's separately reviewed execution config without changing inputs.
        self.run_at('budget');self.assertEqual(len(list((self.root/'budget/checkpoint').glob('accumulator-*'))),1)
    def test_cli_validation_failure_saved_and_no_complete_claim(self):
        cfg=self.root/'bad-config.json';cfg.write_text(json.dumps({'schema':'wrong'}));out=self.root/'failed-cli'
        with self.assertRaises(m.MeasurementError):m.run(cfg,out)
        failures=list((out/'failures').glob('*.gz'));self.assertEqual(len(failures),1)
        self.assertIn('FAILURE',m.load_gzip(failures[0])['status']);self.assertFalse((out/'COMPLETE-MEASUREMENTS.json.gz').exists())
    def test_content_addressed_residue_dedup(self):
        v,f=self.source;a=m.raw_artifact(self.root/'dedup','a',v,f);b=m.raw_artifact(self.root/'dedup','different-role',v,f)
        self.assertEqual(a['path'],b['path']);self.assertEqual(len(list((self.root/'dedup').glob('*.npz'))),1)
    def test_reimport_error_preserves_arrays_before_assertion(self):
        with patch.object(m.CourseStore,'reimport',side_effect=m.MeasurementError('controlled reimport error')):
            with self.assertRaises(m.MeasurementError):self.run_at('bad')
        self.assertTrue(list((self.root/'bad/checkpoint/accumulator-0').glob('*.npz')));self.assertFalse((self.root/'bad/checkpoint/CURRENT.json').exists())
    def test_interrupted_manifest_commit_replays_only_uncommitted_course(self):
        with self.assertRaises(m.CheckpointStop):self.run_at('atomic',stop_after_courses=1)
        real=m.atomic_manifest
        def fail(p,k):
            if Path(p).name=='CURRENT.json':raise OSError('controlled interruption before atomic current replacement')
            return real(p,k)
        with patch.object(m,'atomic_manifest',side_effect=fail),self.assertRaises(OSError):self.run_at('atomic')
        self.assertEqual(json.loads((self.root/'atomic/checkpoint/CURRENT.json').read_text())['completed_course'],0)
        x,_=self.run_at('atomic');y,_=self.run_at('whole');self.assertEqual(clean(x),clean(y))
    def test_repeated_incomplete_next_course_is_not_skipped(self):
        with self.assertRaises(m.CheckpointStop):self.run_at('restart',stop_after_courses=1)
        with patch.object(m,'native_course',side_effect=m.MeasurementError('interrupt in next uncommitted course')):
            with self.assertRaises(m.MeasurementError):self.run_at('restart')
        self.assertEqual(json.loads((self.root/'restart/checkpoint/CURRENT.json').read_text())['completed_course'],0)
        x,_=self.run_at('restart');y,_=self.run_at('whole');self.assertEqual(clean(x),clean(y))

if __name__=='__main__':unittest.main()
