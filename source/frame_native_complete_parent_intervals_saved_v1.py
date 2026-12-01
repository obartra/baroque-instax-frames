from pathlib import Path
import json,sys,time,resource,gc
import numpy as np,shapely
from shapely.geometry import LineString
R=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(R/'source'));import frame_native_combined_positive_mid_subset_v1 as m
Cpath=Path(sys.argv[1]);C=json.loads(Cpath.read_text());D=Path(C['current_analysis']);O=Path(C['output_directory']);O.mkdir(exist_ok=False);T=time.monotonic()
for ref in C['bindings']:m.checked(ref)
with np.load(D/'paths/ACTUAL-PATHS.npz',allow_pickle=False) as z:a={k:z[k]for k in ['points','offset','z','width','height','line','stroke']}
p=a['points']-128;off=a['offset'];lo=np.minimum.reduceat(p,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(p,off[:-1])+a['width'][:,None]/2;tops=np.unique(a['z']);rows=[]
prefix=json.loads(__import__('gzip').decompress((D/'ancestry-output/COMPLETE-COHORT-PREFIX.json.gz').read_bytes()));wanted=[r['stroke']for r in prefix['all_start_parent_owners']];m.require(len(wanted)==len(prefix['all_start_parent_owners']),'Completeactualflaggedparents');
for stroke in wanted:
 ids=np.flatnonzero(a['stroke']==stroke);top=float(a['z'][ids[0]]);prev=float(tops[np.searchsorted(tops,top)-1]);selected=np.flatnonzero((a['z']==prev)|((a['z']==top)&(np.arange(len(a['z']))<ids[0])));bb=(lo[ids].min(axis=0),hi[ids].max(axis=0));rmax=a['width'][ids].max()/2;selected=selected[(lo[selected,0]<=bb[1][0]+rmax)&(hi[selected,0]>=bb[0][0]-rmax)&(lo[selected,1]<=bb[1][1]+rmax)&(hi[selected,1]>=bb[0][1]-rmax)];segs=np.stack([p[off[selected]],p[off[selected+1]-1]],axis=1);support=shapely.union_all(shapely.buffer(shapely.linestrings(segs),a['width'][selected]/2,quad_segs=32));m.require(support.is_valid,'Invalid actual frozen support');record=dict(stroke=stroke,TOP=top,actual_previous_TOP=prev,frozen_support_command_ids=selected.tolist(),support_geometry=m.save(O,'PARENT-%d-FROZEN-SUPPORT'%stroke,support),command_rows=[],all_no_contact_arclength_intervals_mm=[]);cumulative=0.
 for i in ids:
  xy=p[off[i]:off[i+1]];line=LineString(xy);radius=float(a['width'][i]/2);expanded=support.buffer(radius,quad_segs=32);missing=line.difference(expanded);intervals=[]
  for q in shapely.get_parts(missing):
   if q.is_empty:continue
   coords=shapely.get_coordinates(q);arcs=[float(line.project(shapely.Point(x)))for x in coords];intervals.append([cumulative+min(arcs),cumulative+max(arcs)])
  record['all_no_contact_arclength_intervals_mm'].extend(intervals);record['command_rows'].append(dict(command_id=int(i),line=int(a['line'][i]),source_XY=xy.tolist(),TOP=float(a['z'][i]),HEIGHT=float(a['height'][i]),width=float(a['width'][i]),length_mm=line.length,unsupported_geometry=m.save(O,'PARENT-%d-COMMAND-%d-UNSUPPORTED'%(stroke,i),missing),unsupported_interval_arclength_mm=intervals));cumulative+=line.length
 # Join exactly shared path endpoints; no epsilon joining or deletion.
 merged=[]
 for interval in record['all_no_contact_arclength_intervals_mm']:
  if merged and merged[-1][1]==interval[0]:merged[-1][1]=interval[1]
  else:merged.append(interval.copy())
 record.update(exact_adjacent_joined_intervals_mm=merged,total_commanded_centerline_length_mm=cumulative,max_no_frozen_contact_interval_mm=max((b-a for a,b in merged),default=0),leading_no_contact_interval_mm=merged[0][1]if merged and merged[0][0]==0 else 0,anatomy='Current flagged native parent; locate by complete source XY path and current owner component, not ID inheritance',disposition='FINITE_ACTUAL_ORDERED_DEPOSITION_RISK_REQUIRES_PHYSICAL_VALIDATION_NO_REDESIGN_VETO_FROM_FLAG_ALONE');rows.append(record)
r=dict(status='CURRENT_ALL_COMPLETE_FLAG_PARENT_INTERVALS_RAW_NOT_PHYSICAL_APPROVAL',producer=m.binding(__file__),config=m.binding(Cpath),paths=m.binding(D/'paths/ACTUAL-PATHS.npz'),rows=rows,scope='Q32 actual previous and strictly earlier pre-parent support plus Q32 current disk dilation. Complete paths and all noncontact intervals retained, no future/self contact backdating, no area or interval waiver. Nominal floating geometry not calibrated physical adhesion.',resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False);m.atom(O/'REPORT.json',r);print(json.dumps(dict(rows=len(rows),max_interval=max(q['max_no_frozen_contact_interval_mm']for q in rows),resource=r['resource'])))
