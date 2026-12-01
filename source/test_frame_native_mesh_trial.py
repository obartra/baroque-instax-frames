"""Archive/identity controls only. Mock slicing is never native evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import hashlib,json,shutil,unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from frame_native_mesh_trial import run

class NativeMeshTrialControls(unittest.TestCase):
    def fixture(self,d):
        d=Path(d);source=d/'new.npz';np.savez(source,vertices=np.array([[.12345678901234567,2.,3.],[1.,0.,0.],[0.,1.,0.]]),faces=np.array([[0,1,2]]))
        old=str(d/'old.npz');project=d/'base.3mf'
        gray=b'<object id="1" type="model"><mesh><vertices><vertex x="0" y="0" z="0"/></vertices><triangles/></mesh></object>'
        black=b'<object id="2" type="model"><mesh><vertices><vertex x="2" y="2" z="2"/></vertices><triangles/></mesh></object>'
        model=b'<model><resources>'+gray+black+b'<object id="3" type="model"><components><component objectid="1"/><component objectid="2"/></components></object></resources><build><item objectid="3" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>'
        settings=f'<config><plate><model_instance/></plate><object id="3"><part id="1" subtype="normal_part"><metadata key="extruder" value="1"/></part><part id="2" subtype="normal_part"><metadata key="source_file" value="{old}"/><metadata key="name" value="old.npz"/><metadata key="extruder" value="2"/><mesh_stat face_count="0"/></part><metadata face_count="0"/></object></config>'.encode()
        process=b'{"unchanged_process_and_temperature":"220/55","enable_support":"0"}'
        resources={'3D/3dmodel.model':model,'Metadata/model_settings.config':settings,'Metadata/project_settings.config':process,'_rels/.rels':b'EXACT_RELATIONSHIP_BYTES'}
        with ZipFile(project,'w')as z:
            for n,v in resources.items():z.writestr(n,v)
        bound=lambda p:{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        config={'base_project':bound(project),'slicer':bound(Path('/usr/bin/true')),'normal_part_replacements':[{'id':2,'extruder':2,'expected_old_source_file':old,'mesh':bound(source)}],'layer_bands':[[5.4,5.56,.16]]}
        return config,resources,gray

    def test_roundtrip_preserves_material_pose_process_and_exact_arrays(self):
        with TemporaryDirectory()as d:
            d=Path(d);k,old,gray=self.fixture(d);p=d/'config.json';p.write_text(json.dumps(k));out=d/'out'
            def fake_slice(argv,**kwargs):
                shutil.copyfile(out/'Process-Trial-Editable-UNAPPROVED.3mf',out/'Process-Trial-Sliced-UNAPPROVED.3mf')
                (out/'plate_1.gcode').write_text('MOCK_UNIT_TEST_NOT_NATIVE\n');(out/'result.json').write_text('{}');return SimpleNamespace(returncode=0)
            with patch('frame_native_mesh_trial.subprocess.run',side_effect=fake_slice)as call:run(p,out)
            self.assertEqual(call.call_count,1)
            with ZipFile(out/'Process-Trial-Editable-UNAPPROVED.3mf')as z:
                self.assertEqual(z.read('Metadata/project_settings.config'),old['Metadata/project_settings.config']);self.assertEqual(z.read('_rels/.rels'),old['_rels/.rels'])
                raw=z.read('3D/3dmodel.model');self.assertIn(gray,raw);root=ET.fromstring(raw)
                self.assertEqual(root.find('./build/item').get('transform'),'1 0 0 0 1 0 0 0 1 128 128 0')
                vertices=np.array([[float(v.get(c))for c in'xyz']for v in root.findall("./resources/object[@id='2']/mesh/vertices/vertex")])
                np.testing.assert_array_equal(vertices,np.load(k['normal_part_replacements'][0]['mesh']['path'])['vertices'])
                settings=ET.fromstring(z.read('Metadata/model_settings.config'));self.assertEqual(settings.find("./object/part[@id='2']/metadata[@key='extruder']").get('value'),'2')
                bands=ET.fromstring(z.read('Metadata/layer_config_ranges.xml'));self.assertEqual(bands.find('object').get('id'),'1')

    def test_identity_and_existing_profile_rejections_happen_before_slice(self):
        for mutation in ['stale','wrong_material','wrong_source','component_id','existing_profile']:
            with self.subTest(mutation=mutation),TemporaryDirectory()as d:
                d=Path(d);k,resources,_=self.fixture(d)
                if mutation=='stale':k['normal_part_replacements'][0]['mesh']['sha256']='0'*64
                elif mutation=='wrong_material':k['normal_part_replacements'][0]['extruder']=1
                elif mutation=='wrong_source':k['normal_part_replacements'][0]['expected_old_source_file']='other.npz'
                elif mutation=='component_id':k['normal_part_replacements'][0]['id']=3
                else:
                    with ZipFile(k['base_project']['path'],'a')as z:z.writestr('Metadata/layer_config_ranges.xml','<objects/>')
                    k['base_project']['sha256']=hashlib.sha256(Path(k['base_project']['path']).read_bytes()).hexdigest()
                p=d/'config.json';p.write_text(json.dumps(k))
                with patch('frame_native_mesh_trial.subprocess.run')as call:
                    with self.assertRaises(ValueError):run(p,d/'out')
                    call.assert_not_called();self.assertFalse((d/'out').exists())

if __name__=='__main__':unittest.main()
