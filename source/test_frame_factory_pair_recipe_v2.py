"""Metadata/compiler controls. No geometry, rendering or native executed."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import sys

import frame_factory_pair_recipe_v2 as c
import frame_factory as f


class Compiler(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        def file(n,data):
            p=self.p/n;p.write_text(json.dumps(data)if isinstance(data,(dict,list))else data);return c.bind(p)
        self.file=file
        raw=file('raw.npz','source fixture, not loaded')
        a=file('component-a.npz','A');b=file('component-b.npz','B')
        self.assembly={'schema':'frame-configured-assembly/v1','claim':'original_design','design_id':'fixture','platform':{'photo_room_mm':[86.3,54.3,1.2],'hardware_scale':1,'peg_full_height_mm':8},'dependencies':[],'socket_sites':[],'objects':[{'id':'front','operation':'literal_concat','parts':[{'source':a,'role':'engineered_component','to_assembly_4x4':self.pose()},{'source':b,'role':'engineered_component','to_assembly_4x4':self.pose()}]}]}
        profile=file('profile.json',{'profile_id':'original-instax-split-snap-8mm-v1','peg':file('peg.npz','complete profile fixture'),'socket':file('socket.npz','socket fixture'),'source_helpers':[file('helper.py','no execution')]})
        self.k={'schema':'frame-configured-pair-recipe/v1','design_id':'fixture','revision':'r01','claim':'original_design','execution_scope':'diagnostic','diagnostic_purpose':'Resolved metadata only','source':raw,'resolved_pair_config':file('resolved.json',{'current':'fixture'}),'photo_room_mm':[86.3,54.3,1.2],'hardware':{'scale':1,'peg_height_mm':8,'profile_manifest':profile},'process':{'front':{'infill_percent':15,'pattern':'gyroid','min_bead_percent':85},'back':{'infill_percent':100,'pattern':'zigzag','min_bead_percent':85}},'installed_seat':{'state':'provisional','source_to_installed_4x4':self.pose(-.04)},'stages':[{'id':'construct-front','adapter':'assembly','config':file('assembly.json',self.assembly),'artifact':'front_mesh','object_id':'front','depends_on':[]},{'id':'construct-back','adapter':'back','config':None,'artifact':'back_mesh','depends_on':[]}],'print_authorized':False,'publication_authorized':False}

    @staticmethod
    def pose(z=0):return [[1,0,0,0],[0,1,0,0],[0,0,1,z],[0,0,0,1]]

    def compile(self,k=None,name='output'):
        config=self.p/(name+'-input.json');config.write_text(json.dumps(k or self.k))
        # Any accidental geometry subprocess would be a test failure; compile
        # invokes only interpreter metadata subprocesses through stage_contract.
        return c.compile_recipe(config,self.p/name,Path(sys.executable))

    def test_partial_compiles_runner_and_inventory_without_approval(self):
        r=self.compile();self.assertEqual(r['status'],'IE');self.assertEqual(len(r['stages']),2)
        recipe=f.load(r['recipe']['path']);self.assertEqual(recipe['execution_scope'],'diagnostic')
        self.assertEqual(recipe['source'],self.k['source']);self.assertIsNone(recipe['handoff'])
        stage=recipe['stages'][0];self.assertEqual(stage['id'],'construct-front')
        self.assertEqual(stage['depends_on'],[]);self.assertIn('frame_factory_configured_assembly.py',stage['argv'][1])
        config=f.load(stage['argv'][2]);self.assertTrue(config['emit_meshes'])
        self.assertNotIn('emit_meshes',self.assembly)
        inventory=f.load(r['inventory']['path'])
        self.assertTrue(all(v['sha256']is None for v in inventory['artifacts'].values()))
        self.assertTrue(all(v['decision']=='INSUFFICIENT EVIDENCE'for v in inventory['reviews'].values()))
        self.assertFalse(Path(stage['outputs'][0]).exists())

    def test_source_stale_hardware_scaled_and_truncated_rejected(self):
        for mutation in ['source','scale','height']:
            k=copy.deepcopy(self.k)
            if mutation=='source':k['source']['sha256']='0'*64
            elif mutation=='scale':k['hardware']['scale']=.9
            else:k['hardware']['peg_height_mm']=7.9
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.compile(k,mutation)

    def test_finished_pair_not_construction_and_no_single_copy(self):
        for kind in ['finished','single']:
            k=copy.deepcopy(self.k);a=copy.deepcopy(self.assembly)
            if kind=='finished':k['reference_pair']={'front_mesh':a['objects'][0]['parts'][0]['source']}
            else:a['objects'][0]['parts']=a['objects'][0]['parts'][:1]
            k['stages'][0]['config']=self.file(kind+'.json',a)
            with self.assertRaises(ValueError):self.compile(k,kind+'out')

    def test_transform_hardware_scale_and_anisotropy_reject(self):
        for role in ['hardware','engineered_component']:
            k=copy.deepcopy(self.k);a=copy.deepcopy(self.assembly)
            a['objects'][0]['parts'][0]['role']=role;a['objects'][0]['parts'][0]['to_assembly_4x4'][0][0]=1.1
            k['stages'][0]['config']=self.file(role+'.json',a)
            with self.assertRaises(ValueError):self.compile(k,role)

    def test_production_missing_intake_never_downgrades(self):
        k=copy.deepcopy(self.k);k['execution_scope']='production';k.pop('diagnostic_purpose')
        r=self.compile(k);self.assertEqual(r['status'],'IE');self.assertIsNone(r['recipe'])
        self.assertFalse((self.p/'output/recipe.json').exists())
        inventory=f.load(r['inventory']['path']);self.assertEqual(inventory['execution_scope'],'production')

    def test_bad_production_master_source_rejected_before_intake(self):
        k=copy.deepcopy(self.k);k['execution_scope']='production';k.pop('diagnostic_purpose')
        base=self.p/'base.json';f.init(base,'fixture','fixture','original_design')
        data=f.load(base);data['source']=self.file('other-master.npz','other');f.save(base,data)
        k['base_recipe']=c.bind(base)
        with self.assertRaisesRegex(ValueError,'source differs'):self.compile(k)

    def test_fake_seat_approval_or_wrong_subjects_rejected(self):
        for kind in ['approved','wrong-subject']:
            k=copy.deepcopy(self.k)
            if kind=='approved':k['installed_seat']['qualified']=True
            else:k['installed_seat'].update(state='native_derived_claim',evidence=self.file('seat.json',{}),subjects={'front_mesh':self.k['source']})
            with self.assertRaises(ValueError):self.compile(k,kind)

    def test_dag_forward_cycle_and_blocked_dependency(self):
        k=copy.deepcopy(self.k);k['stages'][0]['depends_on']=['construct-back']
        with self.assertRaises(ValueError):self.compile(k,'forward')
        k=copy.deepcopy(self.k);k['stages'].reverse();k['stages'][1]['depends_on']=['construct-back']
        r=self.compile(k,'blocked');self.assertEqual(f.load(r['recipe']['path'])['stages'],[])

    def test_real_intake_validator_preserved_after_production_relocation(self):
        from test_frame_factory_master_intake import MasterIntake
        fixture=MasterIntake();fixture.setUp();self.addCleanup(fixture.doCleanups)
        k=copy.deepcopy(self.k);k.update(design_id='fixture-frame',claim='period_inspired',execution_scope='production',source=f.load(fixture.recipe)['source'],base_recipe=c.bind(fixture.recipe))
        k.pop('diagnostic_purpose')
        a=copy.deepcopy(self.assembly);a['claim']='period_inspired'
        k['stages'][0]['config']=self.file('production-assembly.json',a)
        r=self.compile(k);recipe=f.load(r['recipe']['path'])
        self.assertEqual(recipe['execution_scope'],'production')
        self.assertEqual(recipe['source'],c.bind(k['source']['path']))
        self.assertEqual(recipe['stage1'],f.load(fixture.recipe)['stage1'])
        self.assertTrue(f.stage_contract(Path(r['recipe']['path']),'construct-front')['execution_policy']['production_master_intake_checked'])
        Path(fixture.k['concept']['path']).write_text('changed after compilation')
        with self.assertRaises(ValueError):f.stage_contract(Path(r['recipe']['path']),'construct-front')

    def test_layout_and_optical_register_existing_adapters_without_running(self):
        k=copy.deepcopy(self.k)
        architecture=self.file('architecture.json',{'type':'rectangle','boundary_wkt':'POLYGON ((-50 -40,50 -40,50 40,-50 40,-50 -40))'})
        layout=self.file('layout.json',{'room_xy':[86.3,54.3],'scale':1,'architecture':architecture['path'],'image_center_xy':[0,0],'image_xy':[62,46],'mat_border_mm':7})
        optical=self.file('optical.json',{'design_id':'fixture','front':self.k['source'],'back':self.assembly['objects'][0]['parts'][0]['source']})
        k['stages']=[{'id':'layout','adapter':'layout','config':layout,'depends_on':[]}, {'id':'optical','adapter':'optical','config':optical,'evidence_scope':'existing_bound_evidence','depends_on':['layout']}]
        r=self.compile(k);recipe=f.load(r['recipe']['path'])
        self.assertEqual([s['id']for s in recipe['stages']],['layout','optical-film-border-screen'])
        self.assertEqual(recipe['stages'][1]['depends_on'],['layout'])
        self.assertIn('frame_factory_layout_stage.py',recipe['stages'][0]['script']['path'])
        self.assertIn('frame_film_screen.py',recipe['stages'][1]['script']['path'])
        self.assertTrue(all(not Path(o).exists()for stage in recipe['stages']for o in stage['outputs']))

    def test_known_original_profile_cannot_be_scaled_by_relabeling(self):
        for role in ['engineered_component', 'sculpture', None]:
            k=copy.deepcopy(self.k);a=copy.deepcopy(self.assembly)
            profile=f.load(k['hardware']['profile_manifest']['path'])
            part=a['objects'][0]['parts'][0]
            part['source']=profile['peg']
            if role is None:part.pop('role',None)
            else:part['role']=role
            part['to_assembly_4x4']=[[1.1,0,0,0],[0,1.1,0,0],[0,0,1.1,0],[0,0,0,1]]
            k['stages'][0]['config']=self.file('relabeled-'+str(role)+'.json',a)
            with self.subTest(role=role),self.assertRaisesRegex(ValueError,'hardware cannot be scaled'):
                self.compile(k,'relabeled-'+str(role))

    def test_no_overwrite(self):
        self.compile()
        with self.assertRaises(ValueError):self.compile()

    def test_existing_native_generator_not_slice_and_terminal_dependency(self):
        k=copy.deepcopy(self.k)
        native=self.file('native.json',{'design_id':'fixture','project':self.file('editable.3mf','3mf fixture'),'sliced':self.file('sliced.3mf','slicedfixture'),'gcode':self.file('plate.gcode','G1X1')})
        k['stages']=[{'id':'native-existing','adapter':'native_existing','config':native,'evidence_scope':'existing_bound_evidence','depends_on':[]},k['stages'][0]]
        k['stages'][1]['depends_on']=['native-existing']
        r=self.compile(k);recipe=f.load(r['recipe']['path'])
        self.assertEqual([s['id']for s in recipe['stages']],['native-existing-parse-native','native-existing-ordered-screen','construct-front'])
        self.assertEqual(recipe['stages'][-1]['depends_on'],['native-existing-ordered-screen'])
        self.assertTrue(all('process_trial'not in s['script']['path']for s in recipe['stages']))
        self.assertIn('Existing bound archives',recipe['stages'][0]['evidence_scope'])

    def test_existing_evidence_must_not_masquerade_as_new_geometry(self):
        k=copy.deepcopy(self.k);k['stages'][0]['adapter']='native_existing'
        with self.assertRaises(ValueError):self.compile(k)


if __name__=='__main__':unittest.main()
