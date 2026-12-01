#!/usr/bin/env python3
"""Explicit multipart sliced-resource discovery and strict source-array readback.

Independent multipart decoder; immutable single/two-part entry points are not
called. Every source normal volume, external member and pose is explicitly mapped.
Raw arrays/inventories are saved before geometric/process assertions. No native
launch, geometry operation, small-face cutoff, manufacture or physical approval.
"""
import argparse,json,re,io
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import numpy as np
import frame_native_source_readback as base
from frame_native_single_part_readback import resources,metadata_values
from frame_native_single_height_readback import model_schedule,event_record
import frame_native_single_body_project_stream_v2 as stream

def require(x,m):
 if not x:raise ValueError(m)
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def values(node,allowed):
 out=metadata_values(node);require(set(out)<=set(allowed),'Undeclared object/part process metadata: '+str(set(out)-set(allowed)));return out

def mesh_schema(data):
 stack=[];parents=[]
 for event,node in ET.iterparse(io.BytesIO(data),events=('start','end')):
  name=node.tag.rsplit('}',1)[-1]
  if event=='start':
   if 'mesh'in stack:
    parent=stack[-1]
    if parent=='mesh':require(name in ('vertices','triangles')and not node.attrib,'Unknown mesh container/policy')
    elif parent=='vertices':require(name=='vertex'and set(node.attrib)=={'x','y','z'},'Unknown vertex/paint policy')
    elif parent=='triangles':require(name=='triangle'and set(node.attrib)=={'v1','v2','v3'},'Unknown face/paint policy')
    else:raise ValueError('Unknown nested mesh policy')
   if name=='mesh':require(not node.attrib,'Unknown mesh properties')
   stack.append(name);parents.append(node)
  else:
   parents.pop();stack.pop()
   if parents:parents[-1].remove(node)
   node.clear()

def inventory(path):
 with ZipFile(path)as z:
  names=z.namelist();require(len(names)==len(set(names))and z.testzip()is None,'Bad archive');root=base.structure(z.read('3D/3dmodel.model'));objs=resources(root);items=root.findall('{*}build/{*}item');require(len(root.findall('{*}build'))==1 and len(items)==1,'One build required');item=items[0];require(item.get('printable','1')=='1','Build unprintable');require(all(k in ('objectid','transform','printable')or k.endswith('}UUID')for k in item.attrib),'Unknown build policy');aid=item.get('objectid');assemblies=[o for o in objs if o.get('id')==aid];require(len(assemblies)==1,'Unique assembly required');assembly=assemblies[0];require(len(assembly.findall('{*}components'))==1 and all(c.tag.rsplit('}',1)[-1]=='components'for c in assembly),'One plain assembly required');components=assembly.findall('{*}components/{*}component');require(components,'Empty assembly');rows=[];used=set();used_models={'3D/3dmodel.model'};schema_checked=set()
  for i,c in enumerate(components):
   require(all(k in ('objectid','transform','path')or k.endswith('}path')or k.endswith('}UUID')for k in c.attrib),'Unknown component policy');refs=[v for k,v in c.attrib.items()if k=='path'or k.endswith('}path')];require(len(refs)<=1,'Ambiguous member');member=base.archive_member(refs[0])if refs else'3D/3dmodel.model';identifier=c.get('objectid');require(identifier and identifier.isdecimal()and int(identifier)>0,'Positive mesh ID required');require((member,identifier)not in used,'Repeated mesh resource');used.add((member,identifier));used_models.add(member);data=z.read(member);
   if member not in schema_checked:mesh_schema(data);schema_checked.add(member)
   mr=base.structure(data);mos=resources(mr);mesh=[o for o in mos if o.get('id')==identifier];require(len(mesh)==1 and len(mesh[0].findall('{*}mesh'))==1 and all(n.tag.rsplit('}',1)[-1]=='mesh'for n in mesh[0]),'Plain selected normal mesh required');require(not re.search(rb'<(?:mesh|vertices|triangles)\s+[^>]+>',data),'Paint/material mesh container properties unsupported');external=mr.findall('{*}build')
   if member!='3D/3dmodel.model':require(len(external)<=1 and all(not list(b)for b in external),'External build instance forbidden')
   rows.append(dict(component_index=i,resource_member=member,object_id=int(identifier),assembly_object_id=int(aid),component_attributes=dict(c.attrib),actual_component_4x4=base.transform(c.get('transform')).tolist()))
  actual_objects={(n,o.get('id'))for n in used_models for o in resources(base.structure(z.read(n)))if not(n=='3D/3dmodel.model'and o.get('id')==aid)};require(actual_objects==used,'Extra unused resource object');require({n for n in names if n.lower().endswith('.model')}==used_models,'Extra unused model member');meta=ET.fromstring(z.read('Metadata/model_settings.config'));require(meta.tag=='config'and all(c.tag in ('object','plate','assemble')for c in meta),'Unknown metadata root');require(all(not list(c)and not c.attrib for c in meta.findall('assemble')),'Unknown assembly override');objects=meta.findall('object');plates=meta.findall('plate');require(len(objects)==len(plates)==1 and objects[0].attrib=={'id':aid},'One matching metadata object/plate required');obj=objects[0];require(all(c.tag in ('metadata','part')for c in obj),'Unknown object override');ov=values(obj,('name','extruder'));require(ov.get('extruder')=='1','Assembly must inherit tool1');parts=obj.findall('part');require(len(parts)==len(rows),'Every component needs one normal metadata part');part_ids=[];meta_rows=[]
  for p in parts:
   require(p.get('subtype')=='normal_part'and all(k in ('id','subtype','uuid')for k in p.attrib),'Modifier/paint/extra part forbidden');require(all(c.tag in ('metadata','mesh_stat')for c in p),'Unknown part policy');pid=p.get('id');require(pid not in part_ids,'Duplicate metadata ID');part_ids.append(pid);pv=values(p,('name','extruder','source_file','matrix','source_object_id','source_volume_id','source_offset_x','source_offset_y','source_offset_z'));require(pv.get('extruder',ov['extruder'])=='1','Part uses tool2/undeclared material');meta_rows.append(dict(metadata_part_id=int(pid),attributes=dict(p.attrib),metadata=pv,mesh_stats=[dict(x.attrib)for x in p.findall('mesh_stat')],resolved_extruder=1))
  instances=plates[0].findall('model_instance');require(len(instances)==1,'One metadata instance required');iv=metadata_values(instances[0]);require(iv.get('object_id')==aid and iv.get('instance_id')=='0','Changed metadata instance');return dict(archive=base.bind(path),build_attributes=dict(item.attrib),actual_build_4x4=base.transform(item.get('transform')).tolist(),components=rows,metadata_object=ov,metadata_parts=meta_rows,instance=iv,model_members=sorted(used_models),gcode_members=[n for n in names if n.lower().endswith('.gcode')],effective_settings=json.loads(z.read('Metadata/project_settings.config')))

def face_data(v,f):
 t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n,axis=1)/2;return t,n,area

def compare_part(z,part,row,out,limit):
 sv,sf=stream.arrays(stream.checked(part['source_mesh']));data=z.read(row['resource_member']);v,f=base.mesh_arrays(data,str(row['object_id']));build=np.asarray(part['_build']);component=np.asarray(row['actual_component_4x4']);total=base.rigid(build@component);desired=base.rigid(part['source_to_native_4x4']);inverse=np.eye(4);inverse[:3,:3]=desired[:3,:3].T;inverse[:3,3]=-desired[:3,:3].T@desired[:3,3];a=base.rigid(inverse@total);actual=np.column_stack([v[:,0]*a[j,0]+v[:,1]*a[j,1]+v[:,2]*a[j,2]+a[j,3]for j in range(3)]);commonv=min(len(v),len(sv));commonf=min(len(f),len(sf));delta=np.abs(actual[:commonv]-sv[:commonv]);changed_rows=np.flatnonzero(np.any(f[:commonf]!=sf[:commonf],axis=1));st,sn,sa=face_data(sv,sf);at,an,aa=face_data(actual,f);same_indices=len(f)==len(sf)and np.array_equal(f,sf);normals_flipped=np.flatnonzero(np.einsum('ij,ij->i',sn[:commonf],an[:commonf])<0)if same_indices else np.empty(0,np.int64);collapsed=np.flatnonzero((sa[:commonf]>0)&(aa[:commonf]==0))if same_indices else np.empty(0,np.int64);boundary=.36
 payload=dict(actual_resource_vertices=v,actual_faces=f,actual_source_coordinates=actual,source_vertices=sv,source_faces=sf,absolute_coordinate_deltas=delta,exact_changed_vertex_ids=np.flatnonzero(np.any(delta!=0,axis=1)),above_envelope_vertex_ids=np.flatnonzero(np.any(delta>limit,axis=1)),changed_face_row_ids=changed_rows,missing_source_vertex_ids=np.arange(len(v),len(sv)),extra_actual_vertex_ids=np.arange(len(sv),len(v)),missing_source_face_ids=np.arange(len(f),len(sf)),extra_actual_face_ids=np.arange(len(sf),len(f)),actual_zero_area_face_ids=np.flatnonzero(aa==0),source_zero_area_face_ids=np.flatnonzero(sa==0),positive_source_faces_collapsed=collapsed,source_actual_normal_reversal_face_ids=normals_flipped,source_height_boundary_crossing_face_ids=np.flatnonzero((st[:,:,2].min(1)<boundary)&(st[:,:,2].max(1)>boundary)),actual_height_boundary_crossing_face_ids=np.flatnonzero((at[:,:,2].min(1)<boundary)&(at[:,:,2].max(1)>boundary)))
 raw=out/('PART-'+str(part['sliced']['component_index'])+'-FULL-ARRAYS-AND-FACE-INVENTORIES.npz');np.savez_compressed(raw,**payload);ok=len(v)==len(sv)and same_indices and np.isfinite(actual).all()and float(delta.max(initial=0))<=limit
 return dict(name=part['name'],source_mesh=part['source_mesh'],selector=part['sliced'],full_array_inventory=base.bind(raw),vertices=len(v),source_vertices=len(sv),faces=len(f),source_faces=len(sf),maximum_source_coordinate_delta_mm=float(delta.max(initial=0)),maximum_axis_delta_mm=delta.max(axis=0).tolist(),exact_face_rows_and_indices=same_indices,changed_face_row_ids=changed_rows.tolist(),actual_zero_area_face_ids=payload['actual_zero_area_face_ids'].tolist(),source_zero_area_face_ids=payload['source_zero_area_face_ids'].tolist(),positive_source_faces_collapsed=collapsed.tolist(),normal_reversal_face_ids=normals_flipped.tolist(),actual_build_4x4=build.tolist(),actual_component_4x4=component.tolist(),actual_total_4x4=total.tolist(),source_to_native_4x4=desired.tolist(),actual_resource_to_source_4x4=a.tolist(),all_arrays_and_face_inventories_saved_without_cutoff=True,numeric_source_retention_pass=bool(ok))

def readback(config):
 cp=Path(config).resolve();k=json.loads(cp.read_text());require(k['schema']=='frame-native-positive-volumes-sliced-readback/v2'and k['diagnostic_only']is True,'Diagnostic schema required');out=Path(k['output_directory']);require(not out.exists(),'Preserve outputs');out.mkdir(parents=True);files={key:stream.checked(k[key])for key in ('project','sliced','gcode','paths','parse_audit','strict_editable_readback','full_process_contract','discovery')};save(out/'RAW-INPUTS-BEFORE-ASSERTIONS.json',dict(config=base.bind(cp),inputs={n:base.bind(p)for n,p in files.items()},parts=k['parts'],producer=base.bind(__file__)));inv=inventory(files['sliced']);frozen=json.loads(files['discovery'].read_text());require(inv==frozen,'Actual discovered mapping changed');parts=k['parts'];n=k['expected_normal_part_count'];require(type(n)is int and n>0 and len(parts)==len(inv['components'])==len({p['name']for p in parts})==n,'Exactly declared N unique normal parts required');limit=k['serialization_abs_limit_mm'];require(limit==1e-5,'Frozen serialization-only1e-5 envelope required');indices=set();metadata=set();rows=[]
 with ZipFile(files['sliced'])as z:
  for part in parts:
   sel=part['sliced'];i=sel['component_index'];require(type(i)is int and i in range(n)and i not in indices,'Complete explicit component mapping required');indices.add(i);actual=inv['components'][i];require(all(sel[key]==actual[key]for key in ('component_index','resource_member','object_id','assembly_object_id')),'Sliced selector differs from actual discovery');mid=sel['metadata_part_id'];require(mid not in metadata,'Metadata reused');metadata.add(mid);mr=[p for p in inv['metadata_parts']if p['metadata_part_id']==mid];require(len(mr)==1,'Explicit metadata part missing');require(mr[0]['metadata'].get('name')==part['name'],'Metadata name differs from source mapping');part=dict(part,_build=inv['actual_build_4x4']);rows.append(compare_part(z,part,actual,out,limit))
  eventsliced=event_record(z.read('Metadata/custom_gcode_per_layer.xml'),k['expected_event']);members=inv['gcode_members'];embedded_equal=len(members)==1 and z.read(members[0])==files['gcode'].read_bytes()
 raw=dict(status='RAW_ALL_SIX_ACTUAL_PART_ARRAYS_SAVED_BEFORE_RETENTION_ASSERTIONS',parts=rows,inventory=inv,embedded_gcode_equal=embedded_equal);save(out/'RAW-ALL-SIX-READBACK-BEFORE-ASSERTIONS.json',raw);require(all(r['numeric_source_retention_pass']for r in rows),'Source retention failure; complete arrays and defect IDs preserved');require(metadata=={p['metadata_part_id']for p in inv['metadata_parts']},'Unmapped part');require(embedded_equal,'Exactly one matching embedded Gcode required')
 strict=json.loads(files['strict_editable_readback'].read_text());require({p['name']:p['source_mesh']for p in parts}=={p['name']:p['source_mesh']for p in strict['volumes']},'Source mapping differs from strict editable source set');require(strict['project']==k['project']and strict['all_source_arrays_exact']and strict['normal_volume_count']==n,'Strict editable binding required');process=json.loads(files['full_process_contract'].read_text());es=json.loads(ZipFile(files['project']).read('Metadata/project_settings.config'));ss=inv['effective_settings'];require(len(es)==637 and len(ss)==643,'Complete637editable/643sliced dictionaries required');require(es==process['old_editable637']['settings']==process['candidate_editable637']['settings'],'Complete editable dictionary mismatch');require(ss==process['old_sliced643']['settings']==process['candidate_sliced643']['settings'],'Complete sliced dictionary mismatch');delta={key:[es.get(key),ss.get(key)]for key in sorted(es.keys()|ss.keys())if es.get(key)!=ss.get(key)or(key in es)!=(key in ss)};require(delta==process['exact_prior_engine_delta8'],'Undeclared engine delta');eventeditable=event_record(ZipFile(files['project']).read('Metadata/custom_gcode_per_layer.xml'),k['expected_event']);require(eventeditable==eventsliced,'Height events differ')
 audit=json.loads(files['parse_audit'].read_text());require(audit['project_sha256']==base.digest(files['project'])and audit['sliced_sha256']==base.digest(files['sliced'])and audit['gcode_sha256']==base.digest(files['gcode'])and audit['embedded_gcode_equal'],'Parser bindings differ');require(k['paths']['sha256']==base.digest(files['paths']),'Paths binding differs')
 with np.load(files['paths'],allow_pickle=False)as paths:
  ranges=model_schedule(paths['z'],paths['tool'],.36,.44);counts={str(t):int(np.count_nonzero(paths['tool']==t))for t in (0,1)};require(counts==audit['tools']and ranges==audit['tool_model_z_ranges']and sum(audit['roles'].values())==len(paths['z']),'Parser schedule/count mismatch');require(not any('support'in str(r).lower()or'tower'in str(r).lower()for r in set(paths['role'])),'Support/tower role')
 for item in audit['heat_commands']:
  cmd=item['command'];ts=[float(s[1:])for s in cmd[1:]if s.startswith('S')];allowed=k['allowed_nozzle_temperatures_c']if cmd[0]in('M104','M109')else(k['allowed_bed_temperatures_c']if cmd[0]in('M140','M190')else None);require(allowed is None or not ts or ts[0]in allowed,'Unexpected heat command')
 report=dict(raw,status='STRICT_DECLARED_N_NORMAL_SLICED_NUMERIC_SOURCE_AND_FULL_PROCESS_READBACK_NOT_APPROVAL',normal_part_count=n,config=base.bind(cp),producer=base.bind(__file__),actual_four_stage_settings=dict(old_editable=process['old_editable637']['settings'],old_sliced=process['old_sliced643']['settings'],candidate_editable=es,candidate_sliced=ss),exact_engine_delta=delta,events=[eventeditable,eventsliced],one_model_tool_transition=True,tool_ranges=ranges,tool_counts=counts,actual_tool_commands=audit['actual_tool_commands'],actual_heat_commands=audit['heat_commands'],all_collapses_degenerates_changed_missing_crossing_face_ids_retained=True,no_physical_or_geometry_feature_tolerance_claim=True,native_executed_by_reader=False,print_authorized=False,publication_authorized=False);save(out/'STRICT-SIX-PART-SLICED-READBACK.json',report);return base.bind(out/'STRICT-SIX-PART-SLICED-READBACK.json')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config');p.add_argument('--discover');p.add_argument('--output');a=p.parse_args()
 if a.discover:
  require(a.output and not Path(a.output).exists(),'Fresh discovery output required');save(a.output,inventory(Path(a.discover)));print(json.dumps(base.bind(a.output)))
 else:require(a.config,'Config required');print(json.dumps(readback(a.config),indent=2))
