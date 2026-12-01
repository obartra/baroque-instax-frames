"""Metadata-only binder controls; no mesh producer/renderer/native is executed."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

import frame_factory as f
import frame_factory_pair_evidence as m

I = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]


class EvidenceBinder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name); self.count = 0
        def file(name, value):
            p = self.d / name; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(value) if isinstance(value, (dict,list)) else value)
            return m.binding(p)
        self.file = file
        self.pair = {'design_id':'non-floral-geometric-rail', 'claim':'original_design',
                     'resolved_pair_config':file('resolved.json', {'architecture':'geometric rail metadata fixture'}),
                     'photo_room_mm':[86.3,54.3,1.2], 'process':{'front':{'pattern':'gyroid'},'back':{'pattern':'zigzag'}},
                     'installed_seat':{'state':'provisional','source_to_installed_4x4':I},
                     'artifact_poses':{'front_mesh':I,'back_mesh':I}, 'mat':{'completed_top_mm':.36}}
        pair = file('pair.json', self.pair)
        self.recipe = self.d/'recipe.json'
        f.init(self.recipe, 'geometric rail', self.pair['design_id'], 'original_design', diagnostic_purpose='Metadata fixture only')
        r = f.load(self.recipe); r['compiled_from'] = pair
        script = file('never-executed.py', 'raise AssertionError("must not execute")\n')
        self.outputs = {}
        r['stages'] = []
        for name in ['layout','front','back']:
            out = file(name+'.fixture', 'metadata fixture output '+name); self.outputs[name] = out
            r['stages'].append({'id':name,'kind':'local_processing','script':script,
                               'argv':[sys.executable,script['path']], 'inputs':[], 'outputs':[out['path']],
                               'depends_on':[] if name=='layout' else ['layout'], 'code_dependencies':[],
                               'packages':[], 'no_printer_or_network_actions':True})
        f.save(self.recipe,r); self.cache = self.d/'.factory-cache'; self.cache.mkdir()
        for name in ['layout','front','back']:
            contract = f.stage_contract(self.recipe,name)
            f.save(self.cache/(name+'.json'), {'status':'COMPLETE','cache_key':contract['cache_key'],'outputs':[self.outputs[name]]})
        inventory = file('compile-inventory.json', {'artifacts':{role:{'planned_path':self.outputs[name]['path']} for role,name in [('front_mesh','front'),('back_mesh','back')]}})
        manifest = file('compile-report.json', {'recipe':m.binding(self.recipe),'config':pair,'inventory':inventory,
                        'verified_inputs':[self.pair['resolved_pair_config']],
                        'stages':[{'id':name,'artifact':role} for role,name in [('front_mesh','front'),('back_mesh','back')]]})
        self.k = {'schema':'frame-pair-evidence-bind/v1','recipe':m.binding(self.recipe),'pair_config':pair,
                  'construction_manifest':manifest,
                  'owners':{role:{'stage':name,'output':self.outputs[name]['path']} for role,name in [('front_mesh','front'),('back_mesh','back')]},
                  'templates':{'renderer':{'scope':'installed_pair','config':{'world_bounds_mm':[[-10,-10,-2],[10,10,8]],'subjects':[
                      {'label':'current','parts':[{'path':{'$path':role},'sha256':{'$sha256':role},'color':[.68,.68,.68]} for role in ['front_mesh','back_mesh']]}],
                      'views':[{'name':'FRONT','elevation':90,'azimuth':-90}]}},
                      'optical':{'config':{'design_id':self.pair['design_id'],'front':{'$binding':'front_mesh'},'back':{'$binding':'back_mesh'},'room_mm':{'$context':'/photo_room_mm'}}}}}

    def call(self, k=None):
        self.count += 1; p = self.d/('request'+str(self.count)+'.json'); p.write_text(json.dumps(k or self.k))
        return m.prepare(p,self.d/('prepared'+str(self.count)))

    def rebind_pair(self, value):
        # Simulates a freshly compiled matching metadata fixture, not altered actual evidence.
        rec = self.file('pair.json', value); self.k['pair_config'] = rec
        r = f.load(self.recipe); r['compiled_from'] = rec; f.save(self.recipe,r)
        self.k['recipe'] = m.binding(self.recipe)
        report = f.load(self.k['construction_manifest']['path']);report.update(recipe=self.k['recipe'],config=rec)
        self.k['construction_manifest'] = self.file('compile-report.json',report)

    def test_nonfloral_fixture_prepares_current_hashes_and_pending_only(self):
        r = self.call(); self.assertEqual(len(r['prepared']),2)
        inv = f.load(r['inventory']['path']); self.assertEqual(inv['current_subjects']['back_mesh'],self.outputs['back'])
        self.assertTrue(all(x['decision']=='INSUFFICIENT EVIDENCE' for x in inv['reviews'].values()))
        self.assertEqual(inv['resolved_context']['mat'],self.pair['mat'])
        self.assertEqual(inv['resolved_context']['process'],self.pair['process'])

    def test_split_panels_do_not_establish_installed_pair(self):
        k = copy.deepcopy(self.k)
        parts = k['templates']['renderer']['config']['subjects'][0]['parts']
        k['templates']['renderer']['config']['subjects'] = [
            {'label':'separate front','parts':[parts[0]]},
            {'label':'separate back','parts':[parts[1]]}]
        with self.assertRaisesRegex(ValueError, 'Each renderer panel'):
            self.call(k)

    def test_stale_transitive_cache_and_mesh_rejected(self):
        old = (self.cache/'layout.json').read_text(); c=json.loads(old);c['cache_key']='stale';f.save(self.cache/'layout.json',c)
        with self.assertRaises(ValueError):self.call()
        (self.cache/'layout.json').write_text(old);Path(self.outputs['back']['path']).write_text('changed')
        with self.assertRaises(ValueError):self.call()

    def test_wrong_output_role_and_same_design_other_pair_config_rejected(self):
        k=copy.deepcopy(self.k);k['owners']['back_mesh']=k['owners']['front_mesh']
        with self.assertRaises(ValueError):self.call(k)
        k=copy.deepcopy(self.k);p=copy.deepcopy(self.pair);p['process']={'changed':True};k['pair_config']=self.file('other-pair.json',p)
        with self.assertRaises(ValueError):self.call(k)

    def test_old_subject_native_and_approval_templates_rejected(self):
        for which in ['subject','native','approval','mixed-hash']:
            k=copy.deepcopy(self.k)
            if which=='subject':k['templates']['optical']['config']['back']=self.file('old-back.fixture','old')
            if which=='native':k['templates']['optical']['config']['gcode']='old.gcode'
            if which=='approval':k['templates']['optical']['config']['decision']='PASS'
            if which=='mixed-hash':k['templates']['renderer']['config']['subjects'][0]['parts'][0]['sha256']={'$sha256':'back_mesh'}
            with self.subTest(which=which),self.assertRaises(ValueError):self.call(k)

    def test_provisional_seat_qualification_and_old_native_seat_rejected(self):
        p=copy.deepcopy(self.pair);p['installed_seat']['qualified']=True;self.rebind_pair(p)
        with self.assertRaises(ValueError):self.call()
        p=copy.deepcopy(self.pair);p['installed_seat'].update(state='native_derived_claim',subjects={'old':'pair'},evidence=[]);self.rebind_pair(p)
        with self.assertRaises(ValueError):self.call()

    def test_per_part_nonidentity_pose_pending_and_invalid_pose_rejected(self):
        p=copy.deepcopy(self.pair);p['artifact_poses']['back_mesh'][2][3]=-.04;self.rebind_pair(p)
        r=self.call();self.assertEqual(r['prepared'],[]);self.assertTrue(any('nonidentity'in x['reason'] for x in r['pending_adapters']))
        p=copy.deepcopy(self.pair);p['artifact_poses']['front_mesh'][0][0]=2;self.rebind_pair(p)
        with self.assertRaises(ValueError):self.call()

    def test_legacy_no_constructor_is_IE_not_old_pair_adoption(self):
        k=copy.deepcopy(self.k);k['recipe']=None;k.pop('owners');r=self.call(k)
        self.assertEqual(r['current_subjects'],{});self.assertEqual(r['prepared'],[])

    def test_native_preparation_uses_seed_only_and_new_geometry_inventory(self):
        k=copy.deepcopy(self.k);k['assets']={'seed':{'role':'preparation_seed','binding':self.file('seed.3mf','seed metadata only')}}
        k['templates']['native_preparation']={'subject':'front_mesh','config':{'schema':'frame-native-single-body-project/v1','diagnostic_only':True,
            'base_project':{'$asset':'seed'},'full_normal_mesh':{'$binding':'front_mesh'},'current_geometry_handoff':{'$inventory':True},
            'output_directory':{'$output':'front-native-preparation'}}}
        r=self.call(k);self.assertEqual(len(r['prepared']),3)
        cfg=f.load(next(x['config']['path'] for x in r['prepared'] if x['adapter']=='native_preparation'))
        self.assertEqual(cfg['current_geometry_handoff'],r['inventory'])
        self.assertEqual(cfg['full_normal_mesh'],self.outputs['front'])
        k['templates']['native_preparation']['config']['full_normal_mesh']={'$binding':'back_mesh'}
        with self.assertRaises(ValueError):self.call(k)


if __name__=='__main__':unittest.main()
