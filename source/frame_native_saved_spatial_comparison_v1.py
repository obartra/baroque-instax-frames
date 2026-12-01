#!/usr/bin/env python3
from pathlib import Path
import json,gzip,hashlib,time,sys,gc,collections
import numpy as np,shapely
from shapely.geometry import box
C=json.loads(Path(sys.argv[1]).read_text());O=Path(C['output']);T=time.monotonic();O.mkdir(exist_ok=True)
def B(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return dict(path=str(p),sha256=h.hexdigest())
def check(ref):
 if B(ref['path'])!=ref:raise ValueError('Stale frozen binding '+ref['path'])
for k in ['old_packet','current_packet']:check(C[k])
# No anatomy or route labels are inferred by this generic saved-native comparison.
routes={};oldlabels={}
D={};targets=collections.defaultdict(list);outputbank=O/'COMPLETE-COMPARISON-RAW-GEOMETRY.wkb.gz';outs=outputbank.open('wb');descriptors=[]
def savegeo(g,label):
 raw=g.wkb;data=gzip.compress(raw,mtime=0);ref=len(descriptors);descriptors.append(dict(offset=outs.tell(),length=len(data),raw_sha256=hashlib.sha256(raw).hexdigest(),label=label,empty=g.is_empty,geom_type=g.geom_type,area_mm2=g.area,length_mm=g.length));outs.write(data);return ref
def zkey(z):return round(float(z),6)
for side in ['old','current']:
 k=C[side]
 for ref in k.values():check(ref)
 a=json.loads(gzip.decompress(Path(k['prefix']['path']).read_bytes()));term=json.loads(Path(k['terminal']['path']).read_text());parents=json.loads(Path(k['parents']['path']).read_text());components={r['id']:r for r in a['components']};families={r['id']:r for r in term['native_unrooted_families']};famof={i:f['id']for f in families.values()for i in f['all_member_ids']};byz=collections.defaultdict(list)
 for r in components.values():byz[zkey(r['TOP_mm'])].append(r)
 parentcases={r['stroke']:r for r in parents['cases']};owners={r['stroke']:r for r in a['all_start_parent_owners']}
 D[side]=dict(meta=a,terminal=term,components=components,families=families,famof=famof,byz=byz,parents=parentcases,owners=owners,stream=Path(k['bank']['path']).open('rb'),cache={})
 for fam in families.values():
  for cid in fam['all_member_ids']:
   r=components[cid];targets[zkey(r['TOP_mm'])].append(dict(side=side,kind='family_component',family_id=fam['id'],component_id=cid,TOP=r['TOP_mm'],geometry_ref=r['geometry_ref'],is_first=(cid in fam['all_first_course_ids'])))
 for stroke,owner in owners.items():
  p=parentcases[stroke];targets[zkey(owner['TOP_mm'])].append(dict(side=side,kind='flagged_parent',stroke=stroke,TOP=owner['TOP_mm'],geometry_ref=owner['full_parent_geometry_ref']))
def geom(side,ref):
 d=D[side]
 if ref not in d['cache']:
  rec=d['meta']['descriptors'][ref];d['stream'].seek(rec['offset']);raw=gzip.decompress(d['stream'].read(rec['length']))
  if hashlib.sha256(raw).hexdigest()!=rec['raw_sha256']:raise ValueError('Raw native geometry hash mismatch')
  d['cache'][ref]=shapely.from_wkb(raw)
 return d['cache'][ref]
rows=[];family_geos={s:collections.defaultdict(list)for s in D};whole_byz={s:{zkey(c['TOP']):c['whole_geometry_ref']for c in d['meta']['courses']}for s,d in D.items()}
for top,qs in sorted(targets.items()):
 for q in qs:
  side=q['side'];other='current'if side=='old'else'old';p=geom(side,q['geometry_ref']);lo=np.array(p.bounds[:2]);hi=np.array(p.bounds[2:]);matches=[];rootarea=0.;unrootarea=0.;familyids=set()
  if q['kind']=='family_component':family_geos[side][q['family_id']].append((q['TOP'],q['is_first'],p))
  for r in D[other]['byz'][top]:
   bounds=r['bounds_native_XY']
   if bounds[0]>hi[0]or bounds[1]>hi[1]or bounds[2]<lo[0]or bounds[3]<lo[1]:continue
   g=p.intersection(geom(other,r['geometry_ref']))
   if g.is_empty:continue
   area=g.area;rooted=r['rooted_native_component_ancestry'];fid=D[other]['famof'].get(r['id']);ref=savegeo(g,f'{side}-{q["kind"]}-{q.get("family_id",q.get("stroke"))}-TOP{top}-counterpart-C{r["id"]}')
   matches.append(dict(component_id=r['id'],counterpart_family_id=fid,rooted_native_ancestry=rooted,positive_area_contact=(area>0),overlap_area_mm2=area,raw_geometry_ref=ref))
   if rooted:rootarea+=area
   else:unrootarea+=area
   if area>0 and fid is not None:familyids.add(fid)
  missing=p.difference(geom(other,whole_byz[other][top]));mref=savegeo(missing,f'{side}-complete-target-missing-counterpart-native-TOP{top}')
  row=dict(q,target_area_mm2=p.area,target_bounds_nativeXY=list(p.bounds),counterpart_rooted_overlap_mm2=rootarea,counterpart_unrooted_overlap_mm2=unrootarea,counterpart_positive_unrooted_family_ids=sorted(familyids),complete_target_not_in_counterpart_area_mm2=missing.area,complete_target_not_in_counterpart_empty=missing.is_empty,complete_target_not_in_counterpart_geometry_ref=mref,all_nonempty_component_contacts=matches)
  if q['kind']=='flagged_parent':
   owner=D[side]['owners'][q['stroke']];row['own_owner_and_ordered_contact_evidence']=owner;row['own_parent_contact_case']=D[side]['parents'][q['stroke']]
  rows.append(row)
 (O/'COMPLETED-COURSE-PREFIX.json').write_text(json.dumps(dict(completed_TOP=top,rows=rows,descriptors=descriptors,seconds=time.monotonic()-T),separators=(',',':')))
 for d in D.values():d['cache'].clear()
 gc.collect();print(json.dumps(dict(TOP=top,targets=len(qs),completed=len(rows),seconds=time.monotonic()-T)),flush=True)
family_unions={side:{fid:shapely.union_all([g for z,f,g in gs])for fid,gs in ff.items()}for side,ff in family_geos.items()};xyassociations=[]
for nf,ng in family_unions['current'].items():
 for of,og in family_unions['old'].items():
  if not box(*ng.bounds).intersects(box(*og.bounds)):continue
  g=ng.intersection(og)
  if not g.is_empty:xyassociations.append(dict(current_family_id=nf,old_family_id=of,old_whole_form_group=oldlabels.get(of),old_prospective_route=routes.get(of,{}).get('prospective_route'),positive_area_contact=g.area>0,area_mm2=g.area,raw_geometry_ref=savegeo(g,'ALLHEIGHT-XY-LOCATOR-NOT-TEMPORAL-ROOT')))
family_reports={}
for side in D:
 fs=[]
 for fid,f in D[side]['families'].items():
  rs=[r for r in rows if r['side']==side and r['kind']=='family_component'and r['family_id']==fid];fg=shapely.union_all([g for z,isfirst,g in family_geos[side][fid]if isfirst]);envelope=family_unions[side][fid];growth=envelope.difference(fg);areas=[D[side]['components'][i]['area_mm2']for i in f['all_member_ids']];samecourse=sorted(set(i for r in rs for i in r['counterpart_positive_unrooted_family_ids']));loc=[r for r in xyassociations if r['current_family_id'if side=='current'else'old_family_id']==fid and r['positive_area_contact']]
  state=('MULTICOURSE_UNROOTED_GROWTH'if f['course_count']>1 else'ONE_COURSE_UNROOTED_START')+('_THEN_ROOTED_RECONNECTION'if f['first_rooted_merge_TOP']is not None else'_NO_LATER_ROOTED_MERGE')
  fs.append(dict(**f,chronological_disposition=state,all_member_footprint_union_bounds_sourceXY=[envelope.bounds[0]-128,envelope.bounds[1]-128,envelope.bounds[2]-128,envelope.bounds[3]-128],all_member_native_area_mm2=areas,first_area_mm2=fg.area,max_member_area_mm2=max(areas),allheight_envelope_extension_beyond_first_mm2=growth.area,allheight_envelope_extension_raw_ref=savegeo(growth,'CURRENT-FAMILY-CHRONOLOGICAL-ENVELOPE-GROWTH'),samecourse_counterpart_unrooted_family_ids=samecourse,total_member_counterpart_rooted_overlap_mm2=sum(r['counterpart_rooted_overlap_mm2']for r in rs),total_member_counterpart_unrooted_overlap_mm2=sum(r['counterpart_unrooted_overlap_mm2']for r in rs),total_member_missing_counterpart_area_mm2=sum(r['complete_target_not_in_counterpart_area_mm2']for r in rs),first_course_rows=[r for r in rs if r['is_first']],anatomical_allheightXY_associations=loc,old_whole_form_group=oldlabels.get(fid)if side=='old'else sorted(set(x['old_whole_form_group']for x in loc)),old_route=routes.get(fid,{}).get('prospective_route')if side=='old'else sorted(set(x['old_prospective_route']for x in loc))))
 family_reports[side]=fs
outs.close();allparents={s:[r for r in rows if r['side']==s and r['kind']=='flagged_parent']for s in D};sub=[]
summary=dict(old_families=len(family_reports['old']),current_families=len(family_reports['current']),old_multicourse=sum(x['course_count']>1for x in family_reports['old']),current_multicourse=sum(x['course_count']>1for x in family_reports['current']),all_old_parent_targets=len(allparents['old']),all_current_parent_targets=len(allparents['current']),old_families_with_samecourse_current_unrooted_overlap=sum(bool(x['samecourse_counterpart_unrooted_family_ids'])for x in family_reports['old']),old_families_without_current_unrooted_overlap_but_some_current_rooted_material=sum(not x['samecourse_counterpart_unrooted_family_ids']and x['total_member_counterpart_rooted_overlap_mm2']>0 for x in family_reports['old']),old_families_with_zero_current_native_overlap=sum(x['total_member_counterpart_rooted_overlap_mm2']==0 and x['total_member_counterpart_unrooted_overlap_mm2']==0for x in family_reports['old']))
report=dict(status='COMPLETE_SAVED_OLD_CURRENT_NATIVE_SPATIAL_COMPARISON_NOT_APPROVAL',config=B(sys.argv[1]),producer=B(__file__),summary=summary,family_reports=family_reports,all_flagged_parent_comparisons=allparents,all_family_member_comparisons=[r for r in rows if r['kind']=='family_component'],allheightXY_associations=xyassociations,geometry_descriptors=descriptors,geometry_bank=B(outputbank),seconds=time.monotonic()-T,source_body_CLI_runs=0,limits=['Same-course positive nominal bead area contacts are spatial/rooted component evidence, not complete source fidelity or physical adhesion.','Every old/current family member and flagged parent retained; disappeared native deposits recorded separately, not a fix. No acceptance by area/coursecount.','AllheightXY associations label anatomical neighborhoods only, not future/root ancestry.','Q8 components and Q12 parent footprints are scoped separately; raw boundary-only contacts and missing regions retained.','This is deterministic saved-path comparison, not independent formal manufacturing approval.'])
(O/'REPORT.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(summary=summary,seconds=report['seconds'])))
