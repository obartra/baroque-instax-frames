"""Finite saved residuals plus actual back HEIGHT prisms beyond stock's forward face.

Only actual complete command polylines supply Q12 ink. Outward boxes select work.
Uses the unchanged exercised strict forward-face slab proof. No source geometry,
native generation, area cutoff, repair or approval. Qualified group WKB is hashed;
the actual positive union inside the complete WHITE target union is retained.
"""
from pathlib import Path
from decimal import Decimal,localcontext
import argparse,collections,gc,gzip,hashlib,json,time
import numpy as np
import shapely
from shapely.geometry import LineString,Polygon
import frame_native_full_slab_film_mask_cached_v2 as cache
import frame_native_residual_command_positive_subset_v1 as select
import frame_native_case_ceiling_back_height_positive_v1 as heights
from frame_native_forward_face_positive_slab_v1 import project_forward_face_slab
from frame_native_oblique_film_mask import camera,stock_white

SCHEMA='SAVED_NATIVE_RESIDUAL_FORWARD_FACE_V1'
def binding(p):
 p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(q):
 assert binding(q['path'])==q,('Stale binding',q);return Path(q['path'])
def atom(p,q):
 raw=(json.dumps(q,separators=(',',':'),allow_nan=False)+'\n').encode();p.write_bytes(gzip.compress(raw,mtime=0)if p.suffix=='.gz'else raw)
def fingerprint(g):
 raw=shapely.to_wkb(g);return dict(raw_WKB_SHA256=hashlib.sha256(raw).hexdigest(),raw_bytes=len(raw),empty=g.is_empty,area_mm2=g.area,bounds=list(g.bounds)if not g.is_empty else[],geom_type=g.geom_type)
def atoms(g):
 if g.is_empty:return[]
 if hasattr(g,'geoms'):return[q for part in g.geoms for q in atoms(part)]
 return[fingerprint(g)]
def run(config,out):
 start=time.monotonic();k=json.loads(config.read_text());assert k['schema']==SCHEMA and not out.exists()
 for q in k['dependencies']:checked(q)
 base=json.loads(checked(k['base_report']).read_text());opt=json.loads(checked(k['optical_config']).read_text())
 for q in k.get('additional_bindings',[]):checked(q)
 a=dict(np.load(checked(k['back_paths']),allow_pickle=False));audit=json.loads(checked(k['back_audit']).read_text())
 cache.validate_paths(a);assert len(a['z'])==k['expected_back_commands'] and np.all(a['height']>0) and np.all(a['volume']>0)
 assert sum(audit['tools'].values())==len(a['z'])
 vi=k['view_index'];eye,u,v=camera(*opt['views'][vi][1:]);axis=int(k.get('face_axis_override',np.argmax(np.abs(eye[:2]))));assert abs(eye[axis])>.1
 container=base[k['base_rows_container']]if k.get('base_rows_container')else base
 rows={role:container[key]for role,key in k['roles'].items()};assert len(rows['physical'])==len(opt['poses'])==10
 if 'stress'in rows:assert len(rows['stress'])==20
 if 'controls'in rows:assert len(rows['controls'])==3
 out.mkdir(parents=True);allrows=[];domains=[];cohorts={};knownbase={}
 for role,items in rows.items():
  for index,old in enumerate(items):
   q=old[k['base_case_key']];p=q['pose'];assert q['view_index']==vi
   if role=='physical':assert q['thickness_mm']==1.16 and p==opt['poses'][index]
   white,image,_=stock_white(np.asarray(opt['sheet_center_xy'])+p[:2],opt['sheet_xy_mm'],np.asarray(opt['image_center_xy'])+p[:2],opt['image_xy_mm'],opt['floor_z_mm']+p[2]+q.get('epsilon_floor_mm',0),q['thickness_mm'],u,v)
   oldwhite=old[k['base_white_key']];oldmissing=old[k['base_residual_key']];pos=old[k['base_positive_key']];removed=q['kind']=='enclosure_removed_expected_exposure'
   assert white.wkb==cache.loadgeom(oldwhite).wkb and white.is_valid
   if removed:occ=Polygon()
   else:
    ky=(pos['path'],pos['sha256'])
    if ky not in knownbase:knownbase[ky]=cache.loadgeom(pos)
    occ=knownbase[ky]
   missing=cache.loadgeom(oldmissing);assert white.difference(occ).wkb==missing.wkb and missing.is_valid
   center=np.asarray(opt['sheet_center_xy'])+p[:2];coordinate=float(center[axis]+(opt['sheet_xy_mm'][axis]/2 if eye[axis]>0 else -opt['sheet_xy_mm'][axis]/2))
   key=(axis,coordinate,float(p[2]));cohorts.setdefault(key,dict(targets=[],parts=[],groups=[]))['targets'].append(white)
   rec=dict(role=role,index=index,case=q,white=oldwhite,prior_residual=oldmissing,prior_positive=pos,removed=removed,cohort=key)
   allrows.append(rec)
   if role=='physical'and not missing.is_empty:domains.append((p,missing))
 assert domains,'No unresolved physical domain; no expansion needed'
 for p,g in domains:shapely.prepare(g)
 tr=np.asarray(k['back_installed_translation'],float);assert tr.shape==(3,)
 lo,hi,pad=select.fullpoint_boxes(a['points'],a['offset'],a['width'],a['z'],a['height'],tr);touches=np.zeros(len(a['z']),bool);tested=np.zeros(len(a['z']),bool)
 for p,g in domains:
  posedlo=lo.copy();posedhi=hi.copy();posedlo[:,2]+=p[2];posedhi[:,2]+=p[2];uvlo,uvhi=select.signed_box_projection(posedlo,posedhi,np.stack([u,v]));bb=g.bounds
  ix=np.flatnonzero((uvlo[:,0]<=bb[2])&(uvhi[:,0]>=bb[0])&(uvlo[:,1]<=bb[3])&(uvhi[:,1]>=bb[1]))
  for st in range(0,len(ix),16384):
   ids=ix[st:st+16384];boxes=shapely.box(uvlo[ids,0],uvlo[ids,1],uvhi[ids,0],uvhi[ids,1]);tested[ids]=True;touches[ids]|=shapely.intersects(g,boxes)
  del posedlo,posedhi,uvlo,uvhi
 ids=np.flatnonzero(touches);np.savez_compressed(out/'ALL-ACTUAL-BACK-SELECTION.npz',selected_ids=ids,domain_bounds_tested=tested,exact_missing_domain_touches=touches)
 groups=[];seen=np.zeros(len(a['z']),bool)
 for gi,(top,h)in enumerate(np.unique(np.column_stack([a['z'],a['height']]),axis=0)):
  ii=np.flatnonzero((a['z']==top)&(a['height']==h));assert not seen[ii].any();seen[ii]=True;keep=ii[touches[ii]]
  groups.append(dict(group_id=gi,TOP=float(top),HEIGHT=float(h),all_positive_commands=len(ii),complete_group_IDs_SHA256=hashlib.sha256(ii.tobytes()).hexdigest(),selected_complete_command_ids=keep.tolist(),selected_gcode_lines=a['line'][keep].tolist()))
 assert seen.all()and len(groups)==k['expected_back_groups']
 inventory=dict(schema=SCHEMA,config=binding(config),producer=binding(__file__),all_actual_back_commands=len(a['z']),all_groups=groups,selected_commands=len(ids),selection=binding(out/'ALL-ACTUAL-BACK-SELECTION.npz'),box_numeric_outward_pad_mm=pad,boxes_select_work_only=True,physical_domains_drive_selection=True,stress_or_removed_controls_drive_selection=False,front_geometry_or_native_change=0)
 atom(out/'COMPLETE-ALL-BACK-SELECTION.json',inventory);del lo,hi;gc.collect()
 def budget():
  local=sum(p.stat().st_size for p in out.parent.rglob('*')if p.is_file());assert local<k.get('local_stop_bytes',3900000),('STOP_SAVE_RAW_LOCAL_CAP',local)
  if k.get('campaign_root'):
   total=sum(p.stat().st_size for p in Path(k['campaign_root']).rglob('*')if p.is_file());assert total<k['campaign_stop_bytes'],('STOP_SAVE_RAW_CAMPAIGN_CAP',total)
 for group in groups:
  keep=np.asarray(group['selected_complete_command_ids'],dtype=np.int64)
  if not len(keep):continue
  lines=[LineString(a['points'][a['offset'][i]:a['offset'][i+1]]+tr[:2])for i in keep];ink=shapely.union_all(shapely.buffer(lines,a['width'][keep]/2,quad_segs=12));group['Q12_complete_actual_ink']=fingerprint(ink)
  if not ink.is_valid:cache.savegeom(out,'RAW-INVALID-INK-'+str(group['group_id']),ink);raise ValueError('Invalid raw ink; no repair')
  for key,cr in cohorts.items():
   ax,coordinate,dz=key
   with localcontext()as ctx:
    ctx.prec=100;bottom=Decimal.from_float(group['TOP'])-Decimal.from_float(group['HEIGHT'])+Decimal.from_float(float(tr[2]))+Decimal.from_float(dz);top=Decimal.from_float(group['TOP'])+Decimal.from_float(float(tr[2]))+Decimal.from_float(dz)
   lower=heights.inward_float(bottom,True);upper=heights.inward_float(top,False);assert lower<upper
   pr=project_forward_face_slab(ink,lower,upper,ax,coordinate,eye,u,v)
   rr=dict(group_id=group['group_id'],actual_bottom_decimal=str(bottom),actual_top_decimal=str(top),inward_bottom=lower,inward_top=upper,disposition=pr['disposition'],minimum_actual_depth_margin_mm=pr['minimum_actual_depth_margin_mm'],strict_side_extra_inset_mm=1e-6,selected_fingerprint=fingerprint(pr['selected']),raw_affine_fingerprint=None if pr['raw_affine']is None else fingerprint(pr['raw_affine']),projection_fingerprint=None if pr['projected']is None else fingerprint(pr['projected']))
   cr['groups'].append(rr)
   if pr['disposition']not in ['EMPTY_FORWARD_FACE_NATIVE_SUBSET','VALID_ACTUAL_HEIGHT_FORWARD_FACE_PRISM']:
    refs={name:cache.savegeom(out,'RAW-INVALID-'+str(group['group_id'])+'-'+str(len(cr['groups']))+'-'+name,pr[name])for name in ['selected','raw_affine','projected']if pr[name]is not None};atom(out/'RAW-FAILURE.json',dict(cohort=list(key),group=rr,raw=refs));raise ValueError('Raw forward-face/sweep failure; no repair or omission')
   if pr['projected']is not None:cr['parts'].append(pr['projected'])
  atom(out/'PROJECTION-FINGERPRINT-PREFIX.json.gz',dict(all_groups=groups,cohorts=[dict(key=list(key),groups=cr['groups'])for key,cr in cohorts.items()]));budget()
  del ink,lines;gc.collect()
 saved={}
 for ci,(key,cr)in enumerate(cohorts.items()):
  full=shapely.union_all(cr['parts'])if cr['parts']else Polygon();target=shapely.union_all(cr['targets']);assert full.is_valid and target.is_valid;positive=full.intersection(target);assert positive.is_valid
  # Intersecting the proved positive set retains a sufficient subset; full WHITE is unchanged.
  ref=cache.savegeom(out,'ACTUAL-QUALIFIED-FORWARD-UNION-'+str(ci),positive);rec=dict(key=list(key),full_projection_union_fingerprint=fingerprint(full),retained_qualified_UV_subset=ref,retention_domain='Complete union of full raw WHITE targets in this exact forward-plane/backdz cohort; WHITE itself unchanged',groups=cr['groups']);atom(out/('COHORT-%02d.json.gz'%ci),rec);saved[key]=ref;cr['parts'].clear();cr['targets'].clear();budget()
 results={role:[]for role in rows}
 for old in allrows:
  white=cache.loadgeom(old['white']);extra=cache.loadgeom(saved[old['cohort']]);removed=old['removed']
  if removed:occ=Polygon();sources=[]
  else:occ=shapely.union_all([knownbase[(old['prior_positive']['path'],old['prior_positive']['sha256'])],extra]);sources=[old['prior_positive'],saved[old['cohort']]]
  missing=white.difference(occ);assert occ.is_valid and missing.is_valid
  ref=cache.savegeom(out,old['role']+'-'+str(old['index'])+'-RAW-RESIDUAL',missing)
  results[old['role']].append(dict(case=old['case'],full_raw_WHITE=old['white'],prior_residual=old['prior_residual'],actual_positive_sources=sources,combined_positive_fingerprint=fingerprint(occ),new_raw_residual=ref,all_literal_residual_components=atoms(missing),positive_subset_covers_full_WHITE=missing.is_empty,no_area_cutoff=True,removed_enclosure_exposure_detected=not missing.is_empty if removed else None));budget()
 report=dict(schema=SCHEMA,status='CURRENT_ACTUAL_BACK_FORWARD_FACE_POSITIVE_SUBSET_COMPLETE_NOT_PAIR_APPROVAL',config=binding(config),producer=binding(__file__),base_report=k['base_report'],optical_config=k['optical_config'],back_paths=k['back_paths'],back_audit=k['back_audit'],view_index=vi,view=dict(name=opt['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),complete_selection=binding(out/'COMPLETE-ALL-BACK-SELECTION.json'),all33_rows=results,physical_cases=len(results['physical']),physical_sufficient=sum(q['positive_subset_covers_full_WHITE']for q in results['physical']),all_cohorts=[binding(out/('COHORT-%02d.json.gz'%i))for i in range(len(cohorts))],no_area_cutoff=True,metadata_storage='Lossless gzip JSON for complete group fingerprint prefix and cohort metadata; same v2 numerical calculation and all rows retained',source_native_changes=0,nonempty_is_incomplete_not_full_pair_leak=True,seconds=time.monotonic()-start,print_authorized=False,publication_authorized=False)
 atom(out/'REPORT.json',report);print(json.dumps(dict(report=binding(out/'REPORT.json'),physical=report['physical_sufficient'],cases=report['physical_cases'],selected_commands=len(ids),seconds=report['seconds'])));return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.config.resolve(),a.output.resolve())
