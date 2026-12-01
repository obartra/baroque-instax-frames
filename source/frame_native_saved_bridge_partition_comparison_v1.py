"""Declared saved bridge-ID partition, retaining all counterpart bridge groups and course footprints. No source or native operation. Original complete producer remains immutable."""
from pathlib import Path
import sys,json,time,resource
import numpy as np,shapely
from shapely.geometry import LineString
import frame_native_combined_positive_mid_subset_v1 as m
Cpath=Path(sys.argv[1]);C=json.loads(Cpath.read_text());O=Path(C['output_directory']);O.mkdir(exist_ok=False);T=time.monotonic()
for ref in C['bindings']:m.checked(ref)
def load(path):
 with np.load(path,allow_pickle=False)as z:return{k:z[k]for k in ['points','offset','line','z','width']}
D={};ordered=m.read(C['current_ordered'])
for side in ['old','current']:
 q=C[side];a=load(m.checked(q['paths']));s=m.read(q['screen']);D[side]=dict(a=a,screen=s,groups=s['all_bridge_group_checks'],course={},foot={})
def ink(side,ids):
 a=D[side]['a'];off=a['offset'];p=a['points'];return shapely.union_all([LineString(p[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=32)for i in ids])
def group(side,i):
 d=D[side]
 if i not in d['foot']:
  q=d['groups'][i];a=d['a'];ids=np.flatnonzero((a['line']>=q['line'])&(a['line']<=q['endline']));d['foot'][i]=(ink(side,ids),ids)
 return d['foot'][i]
def course(side,top):
 d=D[side]
 if top not in d['course']:d['course'][top]=ink(side,np.flatnonzero(d['a']['z']==top))
 return d['course'][top]
m.require(len(D['old']['groups'])==C['fixed_old_bridge_count'],'Fixed baseline bridge count changed')
selected=C['selected_bridge_ids']
for side in D:m.require(len(selected[side])==len(set(selected[side])) and all(type(i)is int and 0<=i<len(D[side]['groups'])for i in selected[side]),'Explicit valid bridge partition required')
rows={side:[]for side in D}
for side in ['old','current']:
 other='current'if side=='old'else'old';d=D[side]
 for i,q in enumerate(d['groups']):
  if i not in selected[side]:continue
  g,ids=group(side,i);counterparts=[]
  for j,r in enumerate(D[other]['groups']):
   if r['z']!=q['z']:continue
   h,jds=group(other,j)
   if not g.intersects(h):continue
   de=g.symmetric_difference(h);counterparts.append(dict(bridge_id=j,literal_footprint_equal=de.is_empty,overlap_area_mm2=g.intersection(h).area,symmetric_difference_area_mm2=de.area))
  missing=g.difference(course(other,q['z']));row=dict(bridge_id=i,screen=q,all_command_ids=ids.tolist(),complete_footprint=m.save(O,side+'-BRIDGE-'+str(i)+'-COMPLETE',g),all_same_TOP_bridge_contacts=counterparts,whole_counterpart_course_missing_geometry=m.save(O,side+'-BRIDGE-'+str(i)+'-MISSING-COUNTERPART-COURSE',missing),whole_counterpart_course_missing_area_mm2=missing.area,literal_no_missing_counterpart_course=missing.is_empty)
  if side=='current':row['actual_previous_and_strictly_earlier_banks']=ordered['all_bridges'][i]
  rows[side].append(row);m.atom(O/'COMPLETED-BRIDGE-PREFIX.json',dict(completed_side=side,completed_bridge_id=i,rows=rows,seconds=time.monotonic()-T))
 # Only fixed other-course footprints are cached; never used to backdate actual starts.
 for d0 in D.values():d0['course'].clear()
m.require(all([r['bridge_id']for r in rows[side]]==sorted(selected[side])for side in D),'Partition incomplete');report=dict(status='COMPLETE_DECLARED_BRIDGE_PARTITION_RETAINED_NOT_PHYSICAL_APPROVAL',selected_bridge_ids=selected,complete_old_bridge_count=len(D['old']['groups']),complete_current_bridge_count=len(D['current']['groups']),producer=m.binding(__file__),config=m.binding(Cpath),rows=rows,summary=dict(fixed_old_bridges=len(rows['old']),all_current_bridges=len(rows['current']),old_without_exact_current_bridge_role_match=[r['bridge_id']for r in rows['old']if not any(x['literal_footprint_equal']for x in r['all_same_TOP_bridge_contacts'])],current_without_exact_old_bridge_role_match=[r['bridge_id']for r in rows['current']if not any(x['literal_footprint_equal']for x in r['all_same_TOP_bridge_contacts'])],old_with_material_missing_from_whole_current_course=[r['bridge_id']for r in rows['old']if not r['literal_no_missing_counterpart_course']],current_missing_ordered_bank_ids=[r['bridge_id']for r in rows['current']if not r['actual_previous_and_strictly_earlier_banks']['both_banks_actual_prior_or_earlier_positive']]),limits='Bridge role changes, source material disappearance, positive nominal bank contact and physical bridging are separate. Every old/new footprint and difference saved with no size cutoff. Current banks use strictly previous/earlier actual commands; counterpart whole courses are locator/comparison only and never root starts.',seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,print_authorized=False,publication_authorized=False);m.atom(O/'REPORT.json',report);print(json.dumps(dict(summary=report['summary'],seconds=report['seconds'])))
