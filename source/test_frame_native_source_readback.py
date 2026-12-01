"""Meaningful identity, transform and loss controls for bounded readback."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,tempfile,unittest
import numpy as np
from frame_native_source_readback import readback,digest,transform

class ReadbackTests(unittest.TestCase):
 def fixture(self,root,rotated=False,recenter=False,collapse=False,paint=False,extra_instance=False):
  v=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
  f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
  def mesh(identifier,vs,fs,paint=False):
   vv=''.join('<vertex x="%.17g" y="%.17g" z="%.17g"/>'%tuple(q)for q in vs)
   ff=''.join('<triangle v1="%d" v2="%d" v3="%d"%s/>'%(*q,' p1="1"'if paint else'')for q in fs)
   return f'<object id="{identifier}" type="model"><mesh><vertices>{vv}</vertices><triangles>{ff}</triangles></mesh></object>'
  build='0 1 0 -1 0 0 0 0 1 128 128 0'if rotated else'1 0 0 0 1 0 0 0 1 128 128 0'
  desired=transform(build).tolist();settings={'filament_type':['PLA','PLA'],'nozzle_temperature':['220','220'],'textured_plate_temp':['55','55']}
  meta='<config><object id="3">'+''.join(f'<part id="{i}" subtype="normal_part"><metadata key="extruder" value="{i}"/></part>'for i in[1,2])+'</object><plate><model_instance/></plate></config>'
  sources=[]
  for i in[1,2]:
   p=root/f'source{i}.npz';np.savez_compressed(p,vertices=v+[0,0,i],faces=f);sources.append(p)
  inline=''.join(mesh(i,v+[0,0,i],f)for i in[1,2]);components=''.join(f'<component objectid="{i}"/>'for i in[1,2]);extra='<item objectid="3"/>'if extra_instance else''
  editable=f'<model unit="millimeter"><resources>{inline}<object id="3" type="model"><components>{components}</components></object></resources><build><item objectid="3" transform="{build}"/>{extra}</build></model>'
  shift=np.array([10.,20.,30.])if recenter else np.zeros(3);ct='1 0 0 0 1 0 0 0 1 '+' '.join(map(str,-shift));payload=[]
  for i in[1,2]:
   sv=v+[0,0,i]+shift
   if collapse and i==2:sv[2]=sv[0]
   payload.append(mesh(i+10,sv,f,paint and i==2))
  ext='<model unit="millimeter"><resources>'+''.join(payload)+'</resources></model>'
  comps=''.join(f'<component objectid="{i+10}" p:path="/3D/Objects/parts.model" transform="{ct}"/>'for i in[1,2]);sliced=f'<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" unit="millimeter"><resources><object id="3" type="model"><components>{comps}</components></object></resources><build><item objectid="3" transform="{build}"/></build></model>'
  ep,sp,gp,ap=(root/x for x in['editable.3mf','sliced.3mf','plate_1.gcode','audit.json']);gp.write_text('G1 X1 Y1 E1\n')
  for p,model in[(ep,editable),(sp,sliced)]:
   with ZipFile(p,'w',ZIP_DEFLATED)as z:
    z.writestr('3D/3dmodel.model',model);z.writestr('Metadata/model_settings.config',meta);z.writestr('Metadata/project_settings.config',json.dumps(settings))
    if p==sp:z.writestr('3D/Objects/parts.model',ext);z.writestr('Metadata/plate_1.gcode',gp.read_bytes())
  audit={'project_sha256':digest(ep),'sliced_sha256':digest(sp),'gcode_sha256':digest(gp),'embedded_gcode_equal':True,'roles':{'Outer wall':1},'tools':{'0':1},'tool_model_z_ranges':{'0':[.2,.2]},'heat_commands':[],'actual_tool_commands':[]};ap.write_text(json.dumps(audit));binding=lambda p:{'path':str(p),'sha256':digest(p)}
  k={n:binding(p)for n,p in[('editable',ep),('sliced',sp),('gcode',gp),('parse_audit',ap)]};k['parts']=[{'name':name,'metadata_part_id':i,'extruder':i,'source_mesh':binding(sources[i-1]),'source_to_native_4x4':desired,'editable':{'component_index':i-1,'object_id':i},'sliced':{'component_index':i-1,'object_id':i+10}}for i,name in[(1,'gray'),(2,'black')]];cp=root/'config.json';cp.write_text(json.dumps(k));return cp,k
 def test_exact_parts_and_rotated_recentered_sliced_pose(self):
  with tempfile.TemporaryDirectory()as td:
   r=Path(td);cp,k=self.fixture(r,rotated=True,recenter=True);out=r/'readback.json';readback(cp,out);o=json.loads(out.read_text());self.assertTrue(o['embedded_gcode_equal']);self.assertEqual(len(o['parts']),4)
   for p in o['parts']:self.assertTrue(p['exact_ordered_face_indices_equal']);self.assertLess(p['maximum_source_coordinate_delta_mm'],1e-12)
   self.assertEqual(o['parts'][0]['actual_build_4x4'][0][1],-1);self.assertFalse(o['print_authorized']);self.assertNotIn('PASS',o['status'])
   with self.assertRaisesRegex(ValueError,'Preserve'):readback(cp,out)
 def test_changed_expected_source_faces_rejected(self):
  with tempfile.TemporaryDirectory()as td:
   r=Path(td);cp,k=self.fixture(r);sp=Path(k['parts'][1]['source_mesh']['path']);a=dict(np.load(sp));a['faces'][0]=[0,1,2];np.savez_compressed(sp,**a);k['parts'][1]['source_mesh']['sha256']=digest(sp);cp.write_text(json.dumps(k))
   with self.assertRaisesRegex(ValueError,'face indices'):readback(cp,r/'out.json')
 def test_wrong_material_and_pose_rejected(self):
  for bad in['material','pose']:
   with tempfile.TemporaryDirectory()as td:
    r=Path(td);cp,k=self.fixture(r)
    if bad=='material':k['parts'][1]['extruder']=1
    else:k['parts'][0]['source_to_native_4x4'][0][3]+=1
    cp.write_text(json.dumps(k))
    with self.assertRaises(ValueError):readback(cp,r/'out.json')
 def test_collapsed_sliced_faces_reported_not_deleted_or_approved(self):
  with tempfile.TemporaryDirectory()as td:
   r=Path(td);cp,k=self.fixture(r,collapse=True);out=r/'out.json';readback(cp,out);o=json.loads(out.read_text());p=next(p for p in o['parts']if p['stage']=='sliced'and p['name']=='black');self.assertGreater(p['positive_source_faces_collapsed'],0);self.assertEqual(p['faces'],4);self.assertTrue(p['all_indexed_components_retained'])
 def test_painted_triangles_and_multiple_instances_fail_closed(self):
  for key in['paint','extra_instance']:
   with tempfile.TemporaryDirectory()as td:
    r=Path(td);cp,k=self.fixture(r,**{key:True})
    with self.assertRaises(ValueError):readback(cp,r/'out.json')
 def test_improper_transform_rejected(self):
  with self.assertRaises(ValueError):transform('-1 0 0 0 1 0 0 0 1 0 0 0')

if __name__=='__main__':unittest.main()
