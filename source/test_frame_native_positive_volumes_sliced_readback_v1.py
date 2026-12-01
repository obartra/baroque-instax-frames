import json,tempfile,unittest,copy,io
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import frame_native_positive_volumes_sliced_readback_v1 as r
import frame_native_single_body_project_stream_v2 as shared

class ExactSixSliced(unittest.TestCase):
 def fixture(self,d):
  v=np.array([[0.,0.,0.],[1,0,0],[0,1,0],[0,0,1]]);f=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]],np.int64);parts=[];members={};components=[];meta=[]
  for i in range(6):
   source=d/('source'+str(i)+'.npz');sv=v+[i*3,0,0];np.savez(source,vertices=sv,faces=f);shift=np.array([i+.25,2.5,3.75]);actual=sv-shift;name='part'+str(i);member='3D/Objects/object_'+str(i)+'.model';identifier=i+11;mesh='<mesh><vertices>'+''.join('<vertex x="%s" y="%s" z="%s" />'%tuple(x)for x in actual)+'</vertices><triangles>'+''.join('<triangle v1="%s" v2="%s" v3="%s" />'%tuple(x)for x in f)+'</triangles></mesh>';members[member]=('<model unit="millimeter" xmlns="'+shared.NS+'"><resources><object id="'+str(identifier)+'" type="model">'+mesh+'</object></resources><build/></model>').encode();components.append('<component objectid="'+str(identifier)+'" path="/'+member+'" transform="1 0 0 0 1 0 0 0 1 '+' '.join(map(str,shift))+'"/>');meta.append('<part id="'+str(identifier)+'" subtype="normal_part"><metadata key="name" value="'+name+'"/><mesh_stat face_count="4"/></part>');parts.append(dict(name=name,source_mesh=shared.binding(source),source_to_native_4x4=[[1,0,0,128],[0,1,0,128],[0,0,1,0],[0,0,0,1]],sliced=dict(component_index=i,resource_member=member,object_id=identifier,assembly_object_id=77,metadata_part_id=identifier)))
  members['3D/3dmodel.model']=('<model unit="millimeter" xmlns="'+shared.NS+'"><resources><object id="77" type="model"><components>'+''.join(components)+'</components></object></resources><build><item objectid="77" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/></build></model>').encode();members['Metadata/model_settings.config']=('<config><object id="77"><metadata key="name" value="fixture"/><metadata key="extruder" value="1"/>'+''.join(meta)+'</object><plate><model_instance><metadata key="object_id" value="77"/><metadata key="instance_id" value="0"/></model_instance></plate></config>').encode();members['Metadata/project_settings.config']=b'{}';return parts,members
 def archive(self,path,members):
  with ZipFile(path,'w',ZIP_DEFLATED)as z:
   for n,b in members.items():z.writestr(n,b)
 def test_six_external_normalized_parts_exact_and_rejections(self):
  with tempfile.TemporaryDirectory()as td:
   d=Path(td);parts,members=self.fixture(d);path=d/'good.3mf';self.archive(path,members);inv=r.inventory(path);self.assertEqual(len(inv['components']),6)
   with ZipFile(path)as z:
    for i,p in enumerate(parts):
     p=dict(p,_build=inv['actual_build_4x4']);o=d/str(i);o.mkdir();row=r.compare_part(z,p,inv['components'][i],o,1e-5);self.assertTrue(row['numeric_source_retention_pass']);self.assertEqual(row['maximum_source_coordinate_delta_mm'],0)
   for name,old,new in [('tool',b'value="1"',b'value="2"'),('modifier',b'normal_part',b'modifier_part'),('override',b'<metadata key="name" value="fixture"/>',b'<metadata key="enable_support" value="1"/>')]:
    bad=dict(members);bad['Metadata/model_settings.config']=bad['Metadata/model_settings.config'].replace(old,new,1);bp=d/(name+'.3mf');self.archive(bp,bad)
    with self.assertRaises(ValueError,msg=name):r.inventory(bp)
   for name,old,new in [('paint',b'<triangle v1="0"',b'<triangle paint_color="0" v1="0"'),('container',b'<mesh>',b'<mesh foo="1">'),('unknownnode',b'<vertices>',b'<vertices><unknown/>')]:
    bad=dict(members);bad[parts[0]['sliced']['resource_member']]=bad[parts[0]['sliced']['resource_member']].replace(old,new,1);bp=d/(name+'.3mf');self.archive(bp,bad)
    with self.assertRaises(ValueError,msg=name):r.inventory(bp)
   bad=dict(members);member=parts[0]['sliced']['resource_member'];bad[member]=bad[member].replace(b'<triangle v1="0" v2="2" v3="1"',b'<triangle v1="3" v2="2" v3="1"',1);bp=d/'changed.3mf';self.archive(bp,bad);bi=r.inventory(bp);o=d/'changed';o.mkdir()
   with ZipFile(bp)as z:row=r.compare_part(z,dict(parts[0],_build=bi['actual_build_4x4']),bi['components'][0],o,1e-5)
   self.assertFalse(row['numeric_source_retention_pass']);self.assertEqual(row['changed_face_row_ids'],[0]);self.assertTrue(Path(row['full_array_inventory']['path']).exists())
   bad=dict(members);bad[member]=bad[member].replace(b'<vertex x="0.75" y="-2.5" z="-3.75" />',b'<vertex x="-0.25" y="-2.5" z="-3.75" />',1);bp=d/'collapsed.3mf';self.archive(bp,bad);bi=r.inventory(bp);o=d/'collapsed';o.mkdir()
   with ZipFile(bp)as z:row=r.compare_part(z,dict(parts[0],_build=bi['actual_build_4x4']),bi['components'][0],o,1e-5)
   self.assertFalse(row['numeric_source_retention_pass']);self.assertEqual(row['positive_source_faces_collapsed'],[0,1])
if __name__=='__main__':unittest.main()
