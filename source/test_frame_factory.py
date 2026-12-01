"""Regression checks for stale/failed caches and honest handoff failures."""
import json
from pathlib import Path
import sys
import subprocess
import time
import tempfile
import unittest
from frame_factory import ARTIFACTS, CHECKS, REPORT_SUBJECTS, audit, digest, init, load, run_stage, save
from frame_factory_handoff_draft import build

class FactorySafety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.recipe = self.base/'recipe.json'
        init(self.recipe, 'test-style', 'test-frame', diagnostic_purpose='Local-processing unit-test fixture only.')

    def stage(self, program):
        p = self.base/'process.py'; p.write_text(program)
        recipe = load(self.recipe)
        recipe['stages'] = [{'id': 'build', 'kind': 'local_processing',
          'script': {'path': str(p), 'sha256': digest(p)},
          'argv': [sys.executable, str(p)], 'inputs': [], 'outputs': ['result.txt'],
          'code_dependencies': [], 'packages': [],
          'no_printer_or_network_actions': True}]
        save(self.recipe, recipe)

    def test_cache_reuses_exact_outputs_and_rejects_tampering(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('original')\n")
        self.assertEqual(run_stage(self.recipe, 'build')['status'], 'COMPLETE')
        self.assertEqual(run_stage(self.recipe, 'build')['status'], 'CACHE_HIT')
        (self.base/'result.txt').write_text('tampered')
        with self.assertRaisesRegex(ValueError, 'Stale'): run_stage(self.recipe, 'build')

    def test_legacy_recipe_and_old_cache_remain_diagnostic_replays(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('original')\n")
        d = load(self.recipe); d['schema_version'] = 1
        del d['execution_scope']; del d['diagnostic_purpose']; save(self.recipe, d)
        completed = run_stage(self.recipe, 'build')
        cache = self.base / '.factory-cache/build.json'
        old_record = load(cache)
        for key in ('execution_scope', 'production_master_intake_required',
                    'production_master_intake_checked', 'approval_granted', 'meaning'):
            del old_record[key]
        save(cache, old_record)
        before = cache.read_bytes()
        replay = run_stage(self.recipe, 'build')
        self.assertEqual(replay['status'], 'CACHE_HIT')
        self.assertEqual(replay['cache_key'], completed['cache_key'])
        self.assertEqual(cache.read_bytes(), before)
        self.assertEqual(replay['execution_scope'], 'legacy_diagnostic')
        self.assertFalse(replay['production_master_intake_checked'])
        self.assertFalse(replay['approval_granted'])

    def test_diagnostic_scope_cannot_be_silently_promoted(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('original')\n")
        result = run_stage(self.recipe, 'build')
        self.assertEqual(result['execution_scope'], 'diagnostic')
        self.assertFalse(result['approval_granted'])
        d = load(self.recipe); d['execution_scope'] = 'production'
        d['diagnostic_purpose'] = None; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'requires an explicit'): run_stage(self.recipe, 'build')
        d['schema_version'] = 1; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'cannot assert new production'): run_stage(self.recipe, 'build')

    def test_diagnostics_need_bounded_purpose_and_cannot_assert_handoff(self):
        self.stage("raise RuntimeError('must not execute')\n")
        original = load(self.recipe)
        for changes, reason in [({'diagnostic_purpose': '  '}, 'bounded diagnostic_purpose'),
                                ({'handoff': 'production.json'}, 'cannot assert a production handoff')]:
            with self.subTest(changes=changes):
                save(self.recipe, {**original, **changes})
                with self.assertRaisesRegex(ValueError, reason): run_stage(self.recipe, 'build')
                self.assertFalse((self.base / 'result.txt').exists())

    def test_failed_stage_never_becomes_a_cache_hit(self):
        self.stage('raise SystemExit(7)\n')
        with self.assertRaisesRegex(ValueError, 'Stage failed'): run_stage(self.recipe, 'build')
        with self.assertRaisesRegex(ValueError, 'Prior stage failed'): run_stage(self.recipe, 'build')

    def test_changed_imported_helper_is_not_reused(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('ok')\n")
        helper=self.base/'helper.py';helper.write_text('VALUE=1\n')
        d=load(self.recipe);d['stages'][0]['code_dependencies']=[{'path':str(helper),'sha256':digest(helper)}];save(self.recipe,d)
        run_stage(self.recipe,'build')
        helper.write_text('VALUE=2\n')
        with self.assertRaisesRegex(ValueError,'Stale'): run_stage(self.recipe,'build')

    def test_changed_room_stops_processing(self):
        self.stage("raise RuntimeError('must not run')\n")
        d=load(self.recipe);d['stage2']['photo_room_mm']=[85,54,1.2];save(self.recipe,d)
        with self.assertRaisesRegex(ValueError, 'contract changed'): run_stage(self.recipe, 'build')

    def test_changed_declared_outputs_reject_old_cache(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('ok')\n")
        run_stage(self.recipe, 'build')
        d=load(self.recipe);d['stages'][0]['outputs']=['different.txt'];save(self.recipe,d)
        with self.assertRaisesRegex(ValueError,'inputs/settings changed'): run_stage(self.recipe,'build')

    def test_cache_output_inventory_and_cycles_fail_closed(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('ok')\n")
        run_stage(self.recipe,'build')
        cache=self.base/'.factory-cache/build.json';d=load(cache);d['outputs']=[];save(cache,d)
        with self.assertRaisesRegex(ValueError,'identity/count'): run_stage(self.recipe,'build')
        d=load(self.recipe);d['stages'][0]['depends_on']=['build'];save(self.recipe,d)
        with self.assertRaisesRegex(ValueError,'Cyclic'): run_stage(self.recipe,'build')

    def test_concurrent_duplicate_does_not_execute_twice(self):
        self.stage("from pathlib import Path\nimport time\n"
                   "with Path('executions.txt').open('a') as f:f.write('ran\\n')\n"
                   "deadline=time.monotonic()+5\n"
                   "while not Path('release').exists() and time.monotonic()<deadline:time.sleep(.01)\n"
                   "Path('result.txt').write_text('ok')\n")
        script=Path(__file__).with_name('frame_factory.py')
        argv=[sys.executable,str(script),'run',str(self.recipe),'build']
        first=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline=time.monotonic()+3
            while not (self.base/'executions.txt').exists() and time.monotonic()<deadline:time.sleep(.01)
            self.assertTrue((self.base/'executions.txt').exists())
            second=subprocess.run(argv,capture_output=True,text=True,timeout=3)
            self.assertEqual(second.returncode,2)
        finally:
            (self.base/'release').write_text('go')
            first.communicate(timeout=3)
        self.assertEqual(first.returncode,0)
        self.assertEqual((self.base/'executions.txt').read_text(),'ran\n')
        self.assertEqual(load(self.base/'.factory-cache/build.json')['status'],'COMPLETE')

    def test_direct_downstream_rechecks_upstream_helper(self):
        self.stage("from pathlib import Path\nPath('result.txt').write_text('ok')\n")
        helper=self.base/'helper.py';helper.write_text('VALUE=1\n')
        downstream=self.base/'downstream.py'
        downstream.write_text("from pathlib import Path\nPath('downstream.txt').write_text('ok')\n")
        d=load(self.recipe);d['stages'][0]['code_dependencies']=[{'path':str(helper),'sha256':digest(helper)}]
        d['stages'].append({**d['stages'][0], 'id':'downstream',
            'script':{'path':str(downstream),'sha256':digest(downstream)},
            'argv':[sys.executable,str(downstream)], 'code_dependencies':[],
            'outputs':['downstream.txt'], 'depends_on':['build']})
        save(self.recipe,d);run_stage(self.recipe,'build');run_stage(self.recipe,'downstream')
        helper.write_text('VALUE=2\n')
        with self.assertRaisesRegex(ValueError,'Stale'): run_stage(self.recipe,'downstream')

    def complete_handoff(self):
        p=self.base/'evidence.txt';p.write_text('Test fixture, not a real review.')
        item={'path':str(p),'sha256':digest(p)}
        return {'design_id':'test','source':item,'config':item,
            'artifacts':{k:item for k in ARTIFACTS},
            'checks':{k:{'decision':'PASS','report':item} for k in CHECKS},
            'reviews':{k:{'decision':'PASS','report':item} for k in ('historian','sculpture','manufacturing')},
            'nominal_mat':{'borders_mm':[4,4,4,4],'tolerance_mm':0.1,'basis':'test fixture'},
            'print_authorized':False}

    def test_pending_and_blocked_pass_prefixes_are_not_passes(self):
        d=self.complete_handoff();p=self.base/'handoff.json'
        d['checks']['even_mat']['decision']='PASS_WITH_UNRESOLVED_BLOCKERS'
        d['reviews']['sculpture']['decision']='PASS_PENDING_INDEPENDENT_REVIEW'
        save(p,d);result=audit(p)
        self.assertIn('Check incomplete: even_mat',result['blockers'])
        self.assertIn('Independent sculpture review pending',result['blockers'])

    def test_nonfinite_mat_numbers_cannot_hide_uneven_mat(self):
        for bad in (float('nan'),float('inf'),True):
            with self.subTest(bad=bad):
                d=self.complete_handoff();p=self.base/'handoff.json'
                d['nominal_mat'].update(borders_mm=[4,4,4,40],tolerance_mm=bad)
                save(p,d);self.assertEqual(audit(p)['status'],'INCOMPLETE')

    def test_opaque_and_wrong_artifact_reports_do_not_complete_package(self):
        d=self.complete_handoff();p=self.base/'handoff.json';save(p,d)
        self.assertEqual(audit(p)['status'],'INCOMPLETE')
        report=self.base/'review.json'
        save(report,{'decision':'PASS','blockers':[], 'design_id':'other-frame',
            'revision':'r99','criterion':'sculpture','subjects':{}})
        d['reviews']['sculpture']['report']={'path':str(report),'sha256':digest(report)}
        save(p,d)
        self.assertIn('Unresolved, contradictory or wrong-revision report: sculpture',audit(p)['blockers'])

    def test_complete_assertions_bind_subjects_but_do_not_grant_approval(self):
        d=self.complete_handoff();d['revision']='r01';p=self.base/'handoff.json'
        subjects={**d['artifacts'],'source':d['source'],'config':d['config']}
        for section in ('checks','reviews'):
            for key,wrapper in d[section].items():
                report=self.base/(key+'.json')
                save(report,{'decision':'PASS','blockers':[], 'design_id':'test',
                    'revision':'r01','criterion':key,
                    'subjects':{name:subjects[name]['sha256'] for name in REPORT_SUBJECTS[key]}})
                wrapper['report']={'path':str(report),'sha256':digest(report)}
        save(p,d)
        screened = audit(p)
        self.assertEqual(screened['status'],'EVIDENCE_PACKAGE_COMPLETE_NOT_QUALITY_APPROVAL')
        self.assertEqual(screened['execution_scope'], 'legacy_unbound')
        self.assertFalse(screened['new_production_intake_current'])
        self.assertFalse(screened['approval_granted'])
        r=load(self.base/'sculpture.json');r['subjects']['front_mesh']='0'*64
        save(self.base/'sculpture.json',r)
        d['reviews']['sculpture']['report']['sha256']=digest(self.base/'sculpture.json');save(p,d)
        self.assertIn('Report sculpture does not bind current front_mesh',audit(p)['blockers'])

    def test_handoff_cannot_label_unbound_or_diagnostic_recipe_production(self):
        d = self.complete_handoff(); d.update(revision='r01', execution_scope='production')
        inventory = self.base / 'inventory.json'; out = self.base / 'draft.json'
        save(inventory, d)
        with self.assertRaisesRegex(ValueError, 'requires a bound current recipe'): build(inventory, out)
        self.assertFalse(out.exists())
        self.assertIn('New production handoff scope requires a bound current recipe.', audit(inventory)['blockers'])
        d['recipe'] = {'path': str(self.recipe), 'sha256': digest(self.recipe)}
        save(inventory, d)
        with self.assertRaisesRegex(ValueError, 'contradicts'): build(inventory, out)
        self.assertTrue(any('contradicts' in x for x in audit(inventory)['blockers']))
        del d['execution_scope']; save(inventory, d)
        build(inventory, out)
        self.assertEqual(load(out)['execution_scope'], 'diagnostic')
        self.assertFalse(audit(out)['new_production_intake_current'])

    def test_missing_pair_and_uneven_mat_do_not_pass_audit(self):
        p=self.base/'handoff.json'
        save(p, {'design_id':'test', 'print_authorized':False,
                 'nominal_mat':{'borders_mm':[2,2,2,4], 'tolerance_mm':0.1, 'basis':'measured'}})
        result=audit(p)
        self.assertEqual(result['status'],'INCOMPLETE')
        self.assertIn('Nominal mat is uneven outside declared tolerance.',result['blockers'])
        self.assertIn('Missing artifact: back_mesh', result['blockers'])
        self.assertIn('Independent manufacturing review pending', result['blockers'])

if __name__=='__main__': unittest.main()
