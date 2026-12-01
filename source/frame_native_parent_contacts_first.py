#!/usr/bin/env python3
"""Complete native-parent contacts before optional per-command coverage.

Q12 command beads are cached for the two active courses. Supports are the full
previous course and a strictly earlier current-course prefix. Global support
unions replace the old per-parent bounding-box unions: same eligible commands,
different Boolean sequence, with no physical tolerance or anchorage claim.
"""
from pathlib import Path
import argparse,gzip,hashlib,json
import numpy as np
import shapely
from shapely.geometry import LineString,Point,Polygon
from frame_native_parent_contacts import validate,validate_flags

def binding(p):
 p=Path(p).resolve();h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return dict(path=str(p),sha256=h.hexdigest())

def measure_contacts(a,strokes,on_parent=None):
 """Every selected complete parent; callback(row, footprint) commits one row.

 Starts remain independently flagged even when a whole parent later contacts
 earlier stock. Boundary-only contact is retained as boolean true/area zero.
 """
 validate(a);points,off=a['points'],a['offset'];zs=a['z'];layers=np.unique(zs)
 starts=np.r_[0,np.flatnonzero(np.diff(a['stroke']))+1];stops=np.r_[starts[1:],len(zs)];spans={int(a['stroke'][lo]):(int(lo),int(hi))for lo,hi in zip(starts,stops)}
 if len(spans)!=len(starts):raise ValueError('Repeated noncontiguous parent ID.')
 chosen=[]
 for stroke in set(strokes):
  if isinstance(stroke,(bool,np.bool_)) or not isinstance(stroke,(int,np.integer)):raise ValueError('Integral actual parent ID required.')
  if int(stroke)not in spans:raise ValueError('Absent actual parent: '+str(stroke))
  lo,hi=spans[int(stroke)]
  if zs[lo]!=zs[hi-1] or any(not np.array_equal(points[off[i+1]-1],points[off[i+1]])for i in range(lo,hi-1)):raise ValueError('Parent must be one-course/XY-contiguous.')
  chosen.append((lo,hi,int(stroke)))
 chosen.sort();cache={};previous=Polygon();earlier=Polygon();active=None;cursor=0;rows=[]
 def bead(i):
  if i not in cache:cache[i]=LineString(points[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=12)
  return cache[i]
 def union(ids):return shapely.union_all([bead(int(i))for i in ids])if len(ids)else Polygon()
 for lo,hi,stroke in chosen:
  z=float(zs[lo]);previous_z=layers[layers<z];pz=float(previous_z[-1])if len(previous_z)else None
  if active!=z:
   cache={i:q for i,q in cache.items()if zs[i]==z or zs[i]==pz};pi=np.flatnonzero(zs==pz)if pz is not None else np.array([],dtype=int);previous=union(pi);earlier=Polygon();cursor=int(np.searchsorted(zs,z,side='left'));active=z
  if cursor>lo:raise ValueError('Nonmonotone complete-parent chronology.')
  if cursor<lo:earlier=shapely.union_all([earlier,union(range(cursor,lo))]);cursor=lo
  foot=union(range(lo,hi));both=shapely.union_all([previous,earlier]);start=Point(points[off[lo]]).buffer(float(a['width'][lo])/2,quad_segs=12);end=Point(points[off[hi]-1]).buffer(float(a['width'][hi-1])/2,quad_segs=12)
  row=dict(stroke=stroke,top=z,previous_top=pz,lines=[int(a['line'][lo]),int(a['line'][hi-1])],commands=hi-lo,roles=sorted(set(map(str,a['role'][lo:hi]))),bounds_XY=list(foot.bounds),bead_area_mm2=float(foot.area),previous_contact=bool(foot.intersects(previous)),strictly_earlier_contact=bool(foot.intersects(earlier)),previous_overlap_mm2=float(foot.intersection(previous).area),strictly_earlier_overlap_mm2=float(foot.intersection(earlier).area),coverage={name:dict(start_contact=bool(start.intersects(support)),end_contact=bool(end.intersects(support)))for name,support in [('previous',previous),('previous_or_earlier',both)]},previous_eligible_command_count=int(np.count_nonzero(zs==pz))if pz is not None else 0,strictly_earlier_eligible_command_count=lo-int(np.searchsorted(zs,z,side='left')),coverage_centerline_not_computed=True)
  rows.append(row)
  if on_parent is not None:on_parent(row,foot)
 return rows

def run(config):
 config=Path(config).resolve();k=json.loads(config.read_text());out=Path(k['output_directory']).resolve()
 if k.get('diagnostic_only')is not True or out.exists():raise ValueError('Explicit diagnostic/new directory required.')
 for n in ('actual_paths','screen','parse_audit'):
  if binding(k[n]['path'])!=k[n]:raise ValueError('Stale input: '+n)
 audit=json.loads(Path(k['parse_audit']['path']).read_text());screen=json.loads(Path(k['screen']['path']).read_text())
 if screen['gcode_sha256']!=audit['gcode_sha256']:raise ValueError('Different native Gcode subjects.')
 with np.load(k['actual_paths']['path'],allow_pickle=False)as z:a={n:z[n]for n in z.files}
 flags=screen['all_stroke_start_flags'];validate_flags(a,flags);out.mkdir(parents=True);rows=[];desc=[];bank=out/'COMPLETE-PARENT-FOOTPRINTS.wkb.gz';header=dict(config=binding(config),producer=binding(__file__),inputs={n:k[n]for n in ('actual_paths','screen','parse_audit')},all_original_start_flags=flags,scope=__doc__)
 with bank.open('wb')as f:
  def commit(row,foot):
   raw=shapely.to_wkb(foot);data=gzip.compress(raw,mtime=0);d=dict(offset=f.tell(),length=len(data),raw_sha256=hashlib.sha256(raw).hexdigest());f.write(data);f.flush();desc.append(d);rows.append(dict(**row,geometry_ref=len(desc)-1));tmp=out/'COMPLETE-PARENTS-PREFIX.json.tmp';tmp.write_text(json.dumps(dict(**header,complete_parents=len(rows),cases=rows,geometry_descriptors=desc),separators=(',',':'))+'\n');tmp.replace(out/'COMPLETE-PARENTS-PREFIX.json')
  measure_contacts(a,[r['stroke']for r in flags],commit)
 report=dict(**header,status='COMPLETE_CONTACT_FIRST_COHORT_NOT_START_ANCHORAGE_OR_PRINT_APPROVAL',complete_parents=len(rows),cases=rows,geometry_descriptors=desc,complete_parent_footprints=binding(bank),original_start_flag_count=len(flags),per_command_centerline_coverage='NOT_COMPUTED',support_union_sequence='Full previous-course plus incremental strict-earlier-course prefix; changes numerical Boolean sequence from legacy local unions.',print_authorized=False)
 p=out/'COMPLETE-PARENTS.json';p.write_text(json.dumps(report,indent=2)+'\n');return binding(p)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);print(json.dumps(run(p.parse_args().config),indent=2))
