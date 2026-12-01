"""Explicit immutable full-prefix/selected-v1 reuse for selected native slabs.

The frozen v1 inventory/prepare and projection mathematics remain unchanged.
A reused record keeps its genuine producer and bank lineage in every output.
"""
from pathlib import Path
import argparse,gc,json,time,resource
import shapely
from shapely.geometry import Polygon
import frame_native_selected_group_positive_mask_v1 as v1
m=v1.m;cached=v1.cached;subset=v1.subset;validation=v1.validation;project_plane=v1.project_plane
SCHEMA='IMMUTABLE_SELECTED_NATIVE_PROJECTION_REUSE_V2'
V1_SHA='e1c0d9498bf452235f9039db0435d6d8083d2b97ce02d0612f87414d18391d9a'
def read_contract(path):
 m.require(m.binding(v1.__file__)['sha256']==V1_SHA,'Frozen selected-v1 changed');c,k,inputs=v1.read_contract(path);m.require(c['reuse_schema']==SCHEMA,'Wrong reuse contract')
 refs=c['projection_reuse_sources'];vis=[q['view_index']for q in refs];m.require(len(vis)==len(set(vis))and all(type(i)is int and 0<=i<len(k['views'])for i in vis),'Duplicate/invalid reuse view')
 for q in refs:m.require(q['kind']in ['FROZEN_FULL_PREFIX','IMMUTABLE_SELECTED_V1']and q['group_ids']==sorted(set(q['group_ids'])),'Unknown or duplicate reuse selection');m.checked(q['report']);m.checked(q['producer'])
 return c,k,inputs

def reuse_context(c,k,b,vi):
 spec=next((q for q in c['projection_reuse_sources']if q['view_index']==vi),None);m.require(spec is not None,'Every expansion view needs explicit existing projections');old=m.read(spec['report']);m.require(old['view_index']==vi and old['config']==c['config']and old['producer']==spec['producer'],'Changed reuse view/config/producer')
 eye,u,v=cached.camera(*k['views'][vi][1:]);m.require(old['affine_map']==c['affine_manifest'],'Changed reuse affine/camera lineage')
 if 'view'in old:m.require(all(old['view'][key]==value for key,value in dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()).items()),'Changed saved projection camera')
 else:
  manifest=m.read(c['affine_manifest']);vm=manifest['views'][vi];m.require(manifest['config']==c['config']and manifest['bank']==c['cached_full_bank']and vm['view_index']==vi and all(vm[key]==value for key,value in dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()).items()),'Changed prefix affine camera witness')
 if spec['kind']=='FROZEN_FULL_PREFIX':
  m.require(spec['producer']==m.binding(subset.__file__)and old['bank']==c['cached_full_bank']and old['validation_producer']==m.binding(validation.__file__),'Wrong immutable fullprefix producer/bank')
  full=m.read(c['cached_full_bank']);m.require(full['producer']==m.binding(cached.__file__)and full['config']==c['config'],'Full bank producer/config mismatch');sourcegroups=full['groups'];oldrows=old['projection_records'];allowed=['PROJECTED_UNCHANGED_SLAB'];invalid='OMITTED_WHOLE_INVALID_AFFINE'
 else:
  m.require(old['schema']==v1.SCHEMA and spec['producer']==m.binding(v1.__file__),'Wrong immutable selected-v1 schema/producer')
  prior=m.read(old['contract']);[m.checked(q)for q in prior['dependencies']]
  for key in ['config','source','source_readback','source_vertices','source_faces','expected_commands','expected_groups','cached_full_bank','subject_contract']:m.require(prior.get(key)==c.get(key),'Changed selected-v1 source/process field '+key)
  m.require(old['bank']==prior['selected_bank'],'Changed old selected-v1 bank binding');sourcebank=v1.bank_context(prior,k);sourcegroups=sourcebank['groups'];oldrows=old['selected_projection_records'];allowed=['REUSED_QUALIFIED_SELECTED_PROJECTION','PROJECTED_QUALIFIED_SELECTED_SLAB'];invalid='OMITTED_SELECTED_WHOLE_INVALID_AFFINE'
  m.require(old['group_reconciliation']['selected_group_ids']==sourcebank['selected_group_ids']and old['group_reconciliation']['full_allgroup_projection_claim']is False,'Wrong selected-v1 selection claim')
 rowids=[q['group_id']for q in oldrows];m.require(len(rowids)==len(set(rowids)),'Duplicate old projection group');lookup={}
 for gi in spec['group_ids']:
  m.require(gi in b['selected_group_ids']and gi in rowids,'Reuse group outside source/current selection');g=b['groups'][gi];sg=sourcegroups[gi];row=oldrows[rowids.index(gi)]
  for key in ['group_id','TOP_native_mm','HEIGHT_actual_mm','bottom_installed_mm','top_installed_mm','eligible_whole_slab','positive_commands','command_ids','full_footprint']:m.require(sg[key]==g[key],'Changed actual reuse group/HEIGHT/footprint '+key)
  m.require(row['source_footprint']==g['full_footprint'],'Wrong reuse source footprint')
  if spec['kind']=='FROZEN_FULL_PREFIX':m.require(row['command_ids']==g['command_ids'],'Changed fullprefix command ownership')
  else:m.require(row['command_IDs_sha256']==g['command_IDs_sha256']and row['positive_commands']==g['positive_commands']and row['bottom_installed_mm']==g['bottom_installed_mm']and row['top_installed_mm']==g['top_installed_mm'],'Changed selected-v1 command/HEIGHT ownership')
  m.require(row['status']in allowed+[invalid],'Unknown reuse disposition');lookup[gi]=dict(row=row,report=spec['report'],producer=spec['producer'],kind=spec['kind'],invalid_status=invalid)
 m.require(sorted(set(b['selected_group_ids'])-set(lookup))==c['allowed_new_group_ids_by_view'][str(vi)],'Unreleased new/duplicate projection inventory')
 return lookup

def view(path,vi,out):
 T=time.monotonic();c,k,_=read_contract(path);m.require(type(vi)is int and 0<=vi<len(k['views']),'Invalid fixed view index');b=v1.bank_context(c,k);lookup=reuse_context(c,k,b,vi);m.require(not out.exists(),'Preserve output');out.mkdir(parents=True)
 eye,u,v=cached.camera(*k['views'][vi][1:]);records=[];projected=[];reused=[];new=[]
 for gi in b['selected_group_ids']:
  g=b['groups'][gi];row=dict(group_id=gi,command_IDs_sha256=g['command_IDs_sha256'],positive_commands=g['positive_commands'],source_footprint=g['full_footprint'],bottom_installed_mm=g['bottom_installed_mm'],top_installed_mm=g['top_installed_mm'])
  if not g['eligible_whole_slab']:row['status']='OMITTED_SELECTED_NOT_ABOVE_ALL_DECLARED_WHITE'
  elif gi in lookup:
   reuse=lookup[gi];prior=reuse['row'];row['immutable_reuse_provenance']={key:reuse[key]for key in ['report','producer','kind']}
   if prior['status']!=reuse['invalid_status']:row.update(status='REUSED_QUALIFIED_SELECTED_PROJECTION',projection=prior['projection']);projected.append(validation.geometry(prior['projection']));reused.append(gi)
   else:
    ink=validation.geometry(g['full_footprint']);affine=project_plane(ink,g['bottom_installed_mm'],u,v);raw=cached.loadgeom(prior['raw_invalid_affine']);m.require(not affine.is_valid and affine.wkb==raw.wkb,'Cached invalid affine lacks actual source witness');row.update(status='OMITTED_SELECTED_WHOLE_INVALID_AFFINE',raw_invalid_affine=prior['raw_invalid_affine']);del ink,affine,raw
  else:
   ink=validation.geometry(g['full_footprint']);affine=project_plane(ink,g['bottom_installed_mm'],u,v)
   if not affine.is_valid:row.update(status='OMITTED_SELECTED_WHOLE_INVALID_AFFINE',raw_original=cached.savegeom(out,'GROUP-%d-INVALID-ORIGINAL'%gi,ink),raw_invalid_affine=cached.savegeom(out,'GROUP-%d-INVALID-AFFINE'%gi,affine),reason=str(shapely.is_valid_reason(affine)))
   else:
    q=cached.project_slab(ink,g['bottom_installed_mm'],g['top_installed_mm'],u,v,b['maximum_tested_stock_Z_mm']);row['raw_sweep']=cached.savegeom(out,'GROUP-%d-RAW-SWEEP'%gi,q)
    if not q.is_valid:m.atom(out/'FAILURE.json',dict(group_id=gi,raw_sweep=row['raw_sweep'],reason=str(shapely.is_valid_reason(q))));m.require(False,'Invalid selected sweep; STOP no repair')
    row.update(status='PROJECTED_QUALIFIED_SELECTED_SLAB',projection=row['raw_sweep']);projected.append(q);new.append(gi)
   del ink,affine
  records.append(row);m.atom(out/'PREFIX.json',dict(schema=SCHEMA,contract=m.binding(path),view_index=vi,selected_projection_records=records));gc.collect()
 occ=shapely.union_all(projected)if projected else Polygon();m.require(occ.is_valid,'Invalid selected union; no repair');camera,cases,controls=subset.evaluate_cases(k,vi,out,occ)
 reconciliation=dict(scope='COMPLETE_COMMAND_INVENTORY_WITH_EXPLICIT_SELECTED_GEOMETRY',all_group_ids=b['all_group_ids'],selected_group_ids=b['selected_group_ids'],projected_group_ids=[q['group_id']for q in records if 'projection'in q],intentionally_unselected_group_ids=b['unselected_group_ids'],selected_omitted_group_ids=[q['group_id']for q in records if 'projection'not in q],full_allgroup_projection_claim=False)
 report=dict(schema=SCHEMA,producer=m.binding(__file__),contract=m.binding(path),config=c['config'],bank=c['selected_bank'],affine_map=c['affine_manifest'],view_index=vi,view=camera,selected_projection_records=records,group_reconciliation=reconciliation,cases=cases,controls=controls,all_actual_commands_inventoried=c['expected_commands'],selected_commands=c['expected_selected_commands'],selected_cached_projections_reused=reused,new_projected_group_ids=new,scope='Only declared selected positive groups, with genuine immutable reuse provenance. Legacy full_eligible_slab_projection field means selected union only; no full153 projection claim.',resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False)
 m.atom(out/'REPORT.json',report);validation.validate_case_reports(k,c['config'],c['selected_bank'],[report],m.binding(__file__));print(json.dumps(dict(report=m.binding(out/'REPORT.json'),reused=reused,new=new,resource=report['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();view(a.contract.resolve(),a.view_index,a.output.resolve())
