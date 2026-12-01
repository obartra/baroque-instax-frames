#!/usr/bin/env python3
"""Generic ordered native nominal-bead screen; flags require classification.

Preserves the retained independent per-layer algorithm, including conservative
prior-layer-only bridge intervals. It does not approve adhesion or fine form.
"""
from pathlib import Path
import numpy as np,shapely,json,sys,time,math
from shapely.geometry import LineString,Point
import argparse
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--paths-directory',type=Path,required=True);p.add_argument('--label',default='frame');args=p.parse_args();O=args.paths_directory.resolve();
a=np.load(O/'ACTUAL-PATHS.npz');points=a['points'];off=a['offset'];zs=a['z'];w=a['width'];role=a['role'];stroke=a['stroke'];line=a['line'];prev=None;rows=[];start=time.monotonic();bridge_all=[];flagall=[]
for z in sorted(set(zs)):
 ix=np.flatnonzero(abs(zs-z)<1e-8);groups=[];inds=[];ww=[];roles=[];lines=[];st=[];endlines=[];cur=[];first=None
 def finish():
  if first is None:return
  groups.append(LineString(np.vstack(cur)));inds.append(first);ww.append(w[first]);roles.append(str(role[first]));lines.append(int(line[first]));st.append(int(stroke[first]));endlines.append(int(line[last]))
 for i in ix:
  co=points[off[i]:off[i+1]]
  if first is None:first=i;cur=[co];last=i;continue
  if w[i]==w[first]and stroke[i]==stroke[first]and role[i]==role[first]and np.array_equal(cur[-1][-1],co[0]):cur.append(co[1:]);last=i
  else:finish();first=i;cur=[co];last=i
 finish();gg=np.array(groups,dtype=object);ww=np.array(ww);bb=shapely.buffer(gg,ww/2,quad_segs=8);foot=shapely.union_all(bb);parts=list(foot.geoms)if hasattr(foot,'geoms')else[foot];flo=[];starts=[];bridges=[]
 if prev is not None:
  shapely.prepare(prev)
  flo=[{'area_mm2':g.area,'bounds_XY':list(g.bounds)}for g in parts if not prev.intersects(g)];tree=shapely.STRtree(bb);cache={}
  for j,g in enumerate(gg):
   if j==0 or st[j]!=st[j-1]:
    pt=Point(g.coords[0]);disk=pt.buffer(ww[j]/2,quad_segs=8)
    if not prev.intersects(disk)and not np.any(tree.query(disk,predicate='intersects')<j):
     q={'z':z,'line':lines[j],'stroke':st[j],'role':roles[j],'xy':list(pt.coords)[0],'width':ww[j],'prior_nominal_edge_gap_mm':max(0,pt.distance(prev)-ww[j]/2),'group_length_mm':g.length,'group_endline':endlines[j]};starts.append(q);flagall.append(q)
   if roles[j]=='Bridge':
    if ww[j]not in cache:cache[ww[j]]=prev.buffer(ww[j]/2,quad_segs=8)
    un=g.difference(cache[ww[j]]);uu=list(un.geoms)if hasattr(un,'geoms')else[un];uu=[q for q in uu if not q.is_empty and q.geom_type=='LineString'];q={'z':z,'line':lines[j],'endline':endlines[j],'width':ww[j],'group_length_mm':g.length,'max_prior_uncovered_centerline_interval_mm':max([v.length for v in uu]or[0]),'longest_interval_xy':list(max(uu,key=lambda u:u.length).coords)if uu else[],'group_start_prior_overlap':prev.intersects(Point(g.coords[0]).buffer(ww[j]/2,quad_segs=8)),'group_end_prior_overlap':prev.intersects(Point(g.coords[-1]).buffer(ww[j]/2,quad_segs=8))};bridges.append(q);bridge_all.append(q)
 row={'z':z,'actual_commands':len(ix),'exact_width_role_stroke_contiguous_groups':len(gg),'bead_components':len(parts),'no_prior_overlap_components':flo,'stroke_start_flags':starts,'bridge_groups':len(bridges),'max_bridge_prior_uncovered_interval_mm':max([q['max_prior_uncovered_centerline_interval_mm']for q in bridges]or[0])}
 if prev is None:row['bed_footprints']=[{'area_mm2':g.area,'bounds':list(g.bounds)}for g in parts]
 rows.append(row);prev=foot
 if len(rows)%5==0 or len(rows)==1:print(args.label,len(rows),'Z',z,'seconds',round(time.monotonic()-start,1),'flags',len(flagall),'unattached',sum(len(q['no_prior_overlap_components'])for q in rows),flush=True)
 (O/'ALL-LAYER-CHECKPOINT-PREPARED.json').write_text(json.dumps({'completed_layers':len(rows),'last_z':z,'elapsed_s':time.monotonic()-start,'rows':rows,'method':'Exact same-width/role/stroke contiguous command merging, not geometry simplification; radiuswidth/2 nominal footprint8quadrantsteps. All stroke starts checked vs previous layer plus strictly earlier current groups. Bridgeprior-only spans conservatively retained.'},indent=2)+'\n')
out={'scope':'Independent full actual-layer nominal-bead component/start and bridge screen. This does not guarantee physicaladhesion, bridging, profileclearance, everybeaddeposit orfineformfidelity.','gcode_sha256':json.loads((O/'PARSE-AUDIT.json').read_text())['gcode_sha256'],'logical_layers_completed':len(rows),'positive_commands':len(zs),'whole_layer_no_prior_overlap_component_count':sum(len(q['no_prior_overlap_components'])for q in rows),'stroke_start_flag_count':len(flagall),'all_stroke_start_flags':flagall,'all_bridge_group_checks':bridge_all,'largest_bridge_intervals':sorted(bridge_all,key=lambda q:q['max_prior_uncovered_centerline_interval_mm'],reverse=True)[:15],'rows':rows,'seconds':time.monotonic()-start,'method':'Actual line/arccommands with<=.025mm arc samples; only exactlysamewidth/role/stroke contiguous commands merged. Nominalbead footprints radiuswidth/2,8quadrantsteps. All currentpositiveparts retained,noarea deletion. Sequentialstart test excludesfutureextrusion. Bridgeuncovered spans referencepriorlayer only; separately assessorderedlateralchain ifflagged.'};(O/'ALL-LAYER-SCREEN-PREPARED.json').write_text(json.dumps(out,indent=2)+'\n');print('DONE',args.label,out['logical_layers_completed'],out['whole_layer_no_prior_overlap_component_count'],out['stroke_start_flag_count'],out['seconds'],flush=True)
