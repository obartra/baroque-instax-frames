#!/usr/bin/env python3
"""V3 strict all-array readback with one explicit complete base-settings delta.

No sliced/native compatibility is claimed. All native coordinate bits, source
integer face indices/order, poses and normal metadata resources must be retained,
with no extras, tools or modifiers. Literal master float64 identity is not claimed.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse,json,hashlib
import numpy as np
import frame_native_positive_volumes_project_stream_v2 as prep
import frame_native_single_body_project_stream_v2 as shared

class NativeFloat32ArrayReadback(shared.ArrayReadback):
 def flush(self,kind):
  used,count=self.used[kind],self.count[kind]
  if used:
   source=self.source[kind];target=self.buffers[kind][:used]
   shared.require(count+used<=len(source),'Native array count overflow')
   if kind=='vertex':
    expected=source[count:count+used].astype(np.float32)
    actual=target.astype(np.float32)
    shared.require(np.isfinite(actual).all()and np.array_equal(expected.view(np.uint32),actual.view(np.uint32)),'Native float32 vertex bits changed')
   else:shared.require(np.array_equal(source[count:count+used],target),'Ordered integer face indices changed')
   self.count[kind]+=used;self.used[kind]=0

class MultiReadback:
 def __init__(self,k):
  self.readers={};self.rows=[]
  for p in k['positive_volumes']:
   source=shared.checked(p['source_mesh']);v,f=shared.arrays(source);identifier=str(p['resource_id'])
   self.readers[identifier]=NativeFloat32ArrayReadback(v,f,identifier)
   self.rows.append(dict(name=p['name'],source_mesh=p['source_mesh'],resource_id=p['resource_id'],vertices=len(v),faces=len(f),all_native_float32_vertex_bits_and_ordered_integer_face_indices_exact=True,master_float64_identity_claimed=False,all_components_retained_by_complete_indexed_arrays=True))
 def add(self,kind,attrs,object_id):
  shared.require(object_id in self.readers,'Undeclared output volume');self.readers[object_id].add(kind,attrs,object_id)
 def finish(self):
  for reader in self.readers.values():reader.finish()

def run(path):
 path=Path(path).resolve();entry=shared.binding(path);k=json.loads(path.read_text());shared.require(k['schema']=='frame-native-positive-volumes-editable-readback/v2'and k['diagnostic_only']is True,'Explicit editable diagnostic required')
 config=shared.checked(k['preparation_config']);contract,configref=prep.load_config(config);project=shared.checked(k['project']);shared.checked(k['preparation_report'])
 out=Path(k['output_directory']).resolve();shared.require(not out.exists(),'Preserve existing outputs');out.mkdir(parents=True)
 prep.save(out/'RAW-READBACK-INPUTS-BEFORE-ASSERTIONS.json',dict(config=entry,preparation_config=configref,project=k['project'],positive_volumes=contract['positive_volumes'],scope='Editable archive only; no native, serialization envelope, repair or manufacture claim.'))
 readers=MultiReadback(contract);structure=prep.expected_structure(contract)
 with ZipFile(project)as z:
  names=z.namelist();shared.require(len(names)==len(set(names))and z.testzip()is None,'Bad editable ZIP')
  shared.require([n for n in names if n.lower().endswith('.model')]==[shared.MODEL],'Only one inline model resource member supported')
  root,resources,objects,meshids=shared.model_skeleton(z,structure,readers)
  meta,obj,parts=shared.validated_metadata(z,str(contract['assembly_id']),meshids)
  shared.require(meta.tag=='config'and all(c.tag in ('plate','object')for c in meta),'Unknown metadata container')
  shared.require(obj.attrib=={'id':str(contract['assembly_id'])}and all(c.tag in ('metadata','part')for c in obj),'Unknown object policy/modifier')
  objvals={x.get('key'):x.get('value')for x in obj.findall('metadata')if x.get('key')is not None}
  shared.require(objvals==dict(name=contract['label'],extruder='1'),'Changed parent/default tool, name or object override')
  shared.require(len([x for x in obj.findall('metadata')if x.get('key')is not None])==len(objvals),'Duplicate object metadata')
  totals=[x for x in obj.findall('metadata')if x.get('key')is None]
  shared.require(len(totals)==1 and totals[0].attrib=={'face_count':str(sum(r['faces']for r in readers.rows))},'Changed object face inventory')
  shared.require(all(c.tag in ('metadata','model_instance')for c in meta.find('plate')),'Unknown plate policy')
  instances=meta.findall('plate/model_instance');shared.require(len(instances)==1 and len(meta.findall('plate'))==1,'Exactly one plate/instance required')
  vals={x.get('key'):x.get('value')for x in instances[0].findall('metadata')};shared.require(vals.get('object_id')==str(contract['assembly_id'])and vals.get('instance_id')=='0','Changed metadata instance')
  for p,part,row in zip(contract['positive_volumes'],parts,readers.rows):
   shared.require(part.attrib=={'id':str(p['resource_id']),'subtype':'normal_part'},'Unknown normal-part attributes')
   shared.require(all(c.tag in ('metadata','mesh_stat')for c in part),'Unknown part policy')
   values={x.get('key'):x.get('value')for x in part.findall('metadata')};shared.require(len(values)==len(part.findall('metadata')),'Duplicate part metadata')
   shared.require(values==dict(name=p['name'],extruder='1',source_file=str(Path(p['source_mesh']['path']).resolve())),'Changed part name/tool/source or extra policy')
   stats=part.findall('mesh_stat');shared.require(len(stats)==1 and stats[0].get('face_count')==str(row['faces']),'Changed face statistics')
   row.update(component_transform='IDENTITY',build_transform=contract['build_transform'],normal_part=True,extruder=1)
  settings=shared.limited_read(z,shared.SETTINGS);event=shared.limited_read(z,shared.EVENT)
  shared.require(hashlib.sha256(settings).hexdigest()==contract['settings_member_sha256']and json.loads(settings)==contract['required_settings'],'Full settings mismatch')
  shared.require(hashlib.sha256(event).hexdigest()==contract['height_event_member_sha256'],'Height event mismatch')
  with ZipFile(shared.checked(contract['base_project']))as base:
   original_settings=json.loads(base.read(shared.SETTINGS));delta={key:[original_settings.get(key),contract['required_settings'].get(key)]for key in sorted(original_settings.keys()|contract['required_settings'].keys())if original_settings.get(key)!=contract['required_settings'].get(key)};shared.require(len(original_settings)==len(contract['required_settings'])==637 and delta==contract['expected_base_settings_delta'],'Unexplained completebaseprocessdelta');original=base.namelist();stale=[n for n in original if n.startswith(('Metadata/plate_','Metadata/top_','Metadata/pick_'))]
   shared.require(names==[n for n in original if n not in stale],'Changed archive inventory')
   exact={}
   for name in names:
    if name in (shared.MODEL,shared.META,shared.SETTINGS):continue
    with base.open(name)as f:a=shared.stream_hash(f)
    with z.open(name)as f:b=shared.stream_hash(f)
    shared.require(a==b,'Unselected member differs');exact[name]=a
 shared.require(shared.binding(path)==entry,'Readback config changed');shared.checked(k['project']);shared.checked(k['preparation_config'])
 for p in contract['positive_volumes']:shared.checked(p['source_mesh'])
 result=dict(status='STRICT_EDITABLE_NATIVE_FLOAT32_ALL_DECLARED_NORMALS_POSES_METADATA_AND_FULL_SETTINGS_PASS',config=entry,producer=shared.binding(__file__),preparation_config=configref,project=k['project'],volumes=readers.rows,assembly_id=contract['assembly_id'],normal_volume_count=len(readers.rows),serialization_contract=prep.SERIALIZATION,all_native_float32_coordinates_bitwise_exact=True,all_source_integer_faces_exact=True,master_float64_identity_claimed=False,no_extra_mesh_resource_modifier_or_instance=True,default_object_and_every_volume_tool1=True,full_effective_settings_count=len(contract['required_settings']),settings_member_sha256=contract['settings_member_sha256'],height_event_member_sha256=contract['height_event_member_sha256'],all_unselected_members_byte_identical=exact,complete_base_settings_delta=delta,native_executed=False,sliced_readback='NOT_IMPLEMENTED_OR_CLAIMED_BY_EDITABLE_READER',deposited_overlap_union_rootage_continuity_fit='UNPROVED',adopted=False,print_authorized=False,publication_authorized=False)
 prep.save(out/'STRICT-EDITABLE-READBACK.json',result);return shared.binding(out/'STRICT-EDITABLE-READBACK.json')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);print(json.dumps(run(p.parse_args().config),indent=2))
