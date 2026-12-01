import copy,json,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as ET
import numpy as np
import frame_native_positive_volumes_project_stream_v2 as prep
import frame_native_positive_volumes_editable_readback_v2 as reader
import frame_native_single_body_project_stream_v2 as shared

class MultipartNativeFloat32EditableTest(unittest.TestCase):
 def test_native_float32_stream_and_reject_structural_or_array_changes(self):
  with tempfile.TemporaryDirectory()as temp:
   d=Path(temp);v=np.array([[0.1,-0.0,0],[1.123456789,0,0],[0,1,0],[0,0,1]]);f=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]],dtype=np.int64)
   for i in (1,2):np.savez(d/(str(i)+'.npz'),vertices=v+np.array([i,0,0]),faces=f)
   base=d/'base.3mf';settings=json.dumps({'same':'fixed'}).encode();event=b'<custom_gcodes />'
   model=('<model unit="millimeter" xmlns="'+shared.NS+'"><metadata name="Application">BambuStudio-02.09.02.62</metadata><resources><object id="1" type="model"><mesh><vertices><vertex x="0" y="0" z="0"/></vertices><triangles><triangle v1="0" v2="0" v3="0"/></triangles></mesh></object><object id="3" type="model"><components><component objectid="1"/></components></object></resources><build><item objectid="3" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/></build></model>').encode()
   meta=b'<config><plate><metadata key="plater_name" value="fixture"/><model_instance><metadata key="object_id" value="3"/><metadata key="instance_id" value="0"/></model_instance></plate><object id="3"><metadata key="name" value="fixture"/><metadata key="extruder" value="1"/><part id="1" subtype="normal_part"><metadata key="name" value="source"/><metadata key="extruder" value="1"/><metadata key="source_file" value="old"/><mesh_stat face_count="1"/></part><metadata face_count="1"/></object></config>'
   with ZipFile(base,'w',ZIP_DEFLATED)as z:
    for n,b in [(shared.MODEL,model),(shared.META,meta),(shared.SETTINGS,settings),(shared.EVENT,event),('Metadata/plate_1.gcode',b'stale')]:z.writestr(n,b)
   frozen=d/'prospect.json';prep.save(frozen,dict(fixture=True))
   k=dict(schema=prep.SCHEMA,serialization_contract=prep.SERIALIZATION,diagnostic_only=True,extruder=1,assembly_id=7,build_transform='1 0 0 0 1 0 0 0 1 128 128 0',label='two exact normal fixtures',base_project=shared.binding(base),frozen_alternate_plan=shared.binding(frozen),base_structure=dict(assembly_id=3,part_id=1,expected_resource_ids=['1','3'],expected_components=[dict(objectid='1')],expected_build_items=[dict(objectid='3',transform='1 0 0 0 1 0 0 0 1 128 128 0',printable='1')]),settings_member_sha256=prep.digest(settings),height_event_member_sha256=prep.digest(event),required_settings=json.loads(settings),positive_volumes=[dict(resource_id=i,name='part'+str(i),source_mesh=shared.binding(d/(str(i)+'.npz')))for i in (1,2)],output_directory=str(d/'prep'))
   config=d/'prep.json';prep.save(config,k);screen=prep.preflight(config);r=prep.prepare(config)
   with ZipFile(r['project']['path'])as z:self.assertEqual(screen['model_raw_deflate']['compressed_bytes'],z.getinfo(shared.MODEL).compress_size)
   invalid=dict(k,serialization_contract='literal_float64');prep.save(d/'invalid.json',invalid)
   with self.assertRaises(ValueError):prep.load_config(d/'invalid.json')
   q=dict(schema='frame-native-positive-volumes-editable-readback/v2',diagnostic_only=True,preparation_config=shared.binding(config),preparation_report=r['report'],project=r['project'],output_directory=str(d/'good-read'))
   cp=d/'read.json';prep.save(cp,q);result=reader.run(cp);self.assertTrue(json.loads(Path(result['path']).read_text())['all_native_float32_coordinates_bitwise_exact'])
   with ZipFile(r['project']['path'])as z:original={n:z.read(n)for n in z.namelist()}
   mutations=['coordinate','native_ulp','face','tool','modifier','extraresource','pose']
   for mutation in mutations:
    data=dict(original);name=shared.META if mutation in ('tool','modifier')else shared.MODEL;root=ET.fromstring(data[name])
    if mutation=='coordinate':root.find('{*}resources/{*}object/{*}mesh/{*}vertices/{*}vertex').set('x','9')
    elif mutation=='native_ulp':
     node=root.find('{*}resources/{*}object/{*}mesh/{*}vertices/{*}vertex');value=np.float32(float(node.get('x')));node.set('x',format(float(np.nextafter(value,np.float32('inf'))),'.9g'))
    elif mutation=='face':root.find('{*}resources/{*}object/{*}mesh/{*}triangles/{*}triangle').set('v1','3')
    elif mutation=='tool':root.find('object/part/metadata[@key="extruder"]').set('value','2')
    elif mutation=='modifier':root.find('object/part').set('subtype','modifier_part')
    elif mutation=='extraresource':ET.SubElement(root.find('{*}resources'),shared.CORE+'object',id='88',type='model')
    elif mutation=='pose':root.find('{*}build/{*}item').set('transform','1 0 0 0 1 0 0 0 1 129 128 0')
    data[name]=ET.tostring(root,encoding='UTF-8');bad=d/(mutation+'.3mf')
    with ZipFile(bad,'w',ZIP_DEFLATED)as z:
     for n,b in data.items():z.writestr(n,b)
    probe=copy.deepcopy(q);probe['project']=shared.binding(bad);probe['output_directory']=str(d/('read-'+mutation));pc=d/(mutation+'.json');prep.save(pc,probe)
    with self.assertRaises(ValueError,msg=mutation):reader.run(pc)
if __name__=='__main__':unittest.main()
