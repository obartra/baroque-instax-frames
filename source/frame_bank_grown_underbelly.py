"""Parameterized new-additive bank growth, extracted from Segmental r35.

Caller owns anatomical caps/domain, source/native identity, anchor validity,
serialization of every returned array/residual, guards and actual appearance.
No source mesh is modified and no manufacturing acceptance is returned.
"""
import heapq,math
import numpy as np
import shapely
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from frame_route_containment import certify

def signed_distance(poly,xy):
 p=shapely.points(np.asarray(xy).reshape(-1,2));d=np.asarray(shapely.distance(p,poly.boundary));return np.where(shapely.covers(poly,p),d,-d)

def upper_envelope(caps,xy,slope):
 """Maximum of cap-converging slope-Lipschitz envelopes, not an XY hull."""
 if not caps:raise ValueError('Explicit complete caps required')
 return np.maximum.reduce([np.minimum(c['top_z'],c['floor_z']+slope*signed_distance(c['poly'],xy))for c in caps])

def select_shared_roots(domain,initial_bank,targets,*,diameter,angle_degrees,construction_resolution_mm,on_geometry,on_iteration=None,candidate_center_clearance_mm=0.,on_candidate=None):
 """Fixed finite root selection with cached heuristic scoring + DIRECT proof.

 Center clearance geometrically moves the fixed-radius disk inward; the
 default0 preserves prior candidate coordinates. Candidate callbacks save full
 disk/certificate metadata before scoring.
 A fast score uses complete cap-minus-current-bank-reach subset disk reach.
 It is a heuristic only: finite GEOS buffer/union arithmetic may differ. Every
 selected root is DIRECTly checked against complete union(bank,disk).buffer
 for ALL remaining caps. No fast false is geometric impossibility. Callbacks
 retain complete per-cap raw missing geometries and iteration/pending state.
 """
 if not 0<angle_degrees<90 or diameter<=0 or not math.isfinite(candidate_center_clearance_mm)or candidate_center_clearance_mm<0:raise ValueError('Finite positive diameter/angle and nonnegative finite center clearance required')
 slope=math.tan(math.radians(angle_degrees));clear=domain.buffer(-(diameter/2+candidate_center_clearance_mm),quad_segs=32);bank=initial_bank;candidates=[];roots=[]
 byid={t['id']:t for t in targets}
 if len(byid)!=len(targets):raise ValueError('Unique target IDs required')
 floors=sorted(set(t['floor_z']for t in targets));diskreach={}
 for t in targets:
  if not t['root_eligible']:continue
  center=t['cap'].centroid
  if clear.is_empty:
   candidates.append(dict(id=t['id'],top_z=t['top_z'],disk=shapely.Polygon(),certificate=dict(accepted=False,status='NO_FIXED_WIDTH_INSET_DOMAIN'),raw_ref=None))
   if on_candidate:on_candidate(dict(id=t['id'],top_z=t['top_z'],certificate=candidates[-1]['certificate'],raw_ref=None,disk_ref=on_geometry(shapely.Polygon(),'complete_fixed_candidate_disk',target=t['id']),candidate_center_clearance_mm=candidate_center_clearance_mm))
   continue
  q=shapely.shortest_line(center,clear);point=shapely.get_point(q,1)if not clear.covers(center)else center;disk=point.buffer(diameter/2,quad_segs=32)
  cert,raw=certify(disk,domain,midpoint_depth=0,mode='engineering_resolution_bounded',construction_resolution_mm=construction_resolution_mm)
  candidates.append(dict(id=t['id'],top_z=t['top_z'],disk=disk,certificate=cert,raw_ref=on_geometry(raw,'candidate_root_outside_domain',target=t['id'])))
  if on_candidate:on_candidate(dict(id=t['id'],top_z=t['top_z'],certificate=cert,raw_ref=candidates[-1]['raw_ref'],disk_ref=on_geometry(disk,'complete_fixed_candidate_disk',target=t['id']),candidate_center_clearance_mm=candidate_center_clearance_mm))
  diskreach[t['id']]={h:disk.buffer(h/slope,quad_segs=128)for h in floors}
 used=set();remaining=set(byid);iteration=0
 while remaining:
  reach={h:bank.buffer(h/slope,quad_segs=128)for h in sorted({byid[i]['floor_z']for i in remaining})}
  residual={i:byid[i]['cap'].difference(reach[byid[i]['floor_z']])for i in remaining};already=[i for i,r in residual.items()if r.is_empty];remaining.difference_update(already)
  if not remaining:break
  scored=[]
  for c in candidates:
   if not c['certificate']['accepted']or c['id']in used:continue
   covered=[i for i in remaining if residual[i].difference(diskreach[c['id']][byid[i]['floor_z']]).is_empty]
   if covered:scored.append((-len(covered),c['top_z'],c['id'],c,covered))
  if not scored:
   row=dict(iteration=iteration,chosen_id=None,status='FAST_SCORE_EXHAUSTED_NOT_GEOMETRIC_IMPOSSIBILITY',remaining_ids=sorted(remaining),complete_pending=[dict(id=i,raw_missing_ref=on_geometry(residual[i],'pending_full_cap_minus_current_bank_reach',iteration=iteration,target=i))for i in sorted(remaining)])
   if on_iteration:on_iteration(row)
   break
  _,_,_,c,fastcovered=min(scored,key=lambda r:r[:3]);used.add(c['id']);newbank=shapely.union_all([bank,c['disk']]);directreach={h:newbank.buffer(h/slope,quad_segs=128)for h in reach};directcovered=[];rows=[]
  for i in sorted(remaining):
   h=byid[i]['floor_z'];fastmissing=residual[i].difference(diskreach[c['id']][h]);directmissing=byid[i]['cap'].difference(directreach[h]);ok=directmissing.is_empty
   if ok:directcovered.append(i)
   rows.append(dict(id=i,fast_claim=fastmissing.is_empty,DIRECT_complete_cap_EMPTY=ok,raw_fast_missing_ref=on_geometry(fastmissing,'whole_cap_fast_missing',iteration=iteration,target=i),raw_DIRECT_missing_ref=on_geometry(directmissing,'whole_cap_DIRECT_missing',iteration=iteration,target=i),raw_fast_DIRECT_residual_difference_ref=on_geometry(fastmissing.symmetric_difference(directmissing),'whole_cap_fast_DIRECT_residual_difference',iteration=iteration,target=i)))
  if directcovered:bank=newbank;roots.append(dict(**c,covered_ids=directcovered,fast_claimed_ids=fastcovered));remaining.difference_update(directcovered)
  row=dict(iteration=iteration,chosen_id=c['id'],status='DIRECT_VERIFIED_SELECTED'if directcovered else'FAST_CANDIDATE_DIRECT_UNRESOLVED_NOT_SELECTED',fast_claimed_ids=fastcovered,DIRECT_covered_ids=directcovered,all_complete_target_checks=rows,selected_ids=[r['id']for r in roots],remaining_ids=sorted(remaining))
  if on_iteration:on_iteration(row)
  iteration+=1
 return bank,candidates,roots,sorted(remaining)

def arrival_graph(domain,bank,caps,*,base_z,step,bounds,angle_degrees):
 """Whole-segment graph + continuous global-bank seed segments.

 Derived from frozen Segmental r35. Caps supply per-target floor/top; their
 maximum envelope remains slope-Lipschitz. Returned full graph is evidence.
 """
 if step<=0 or not 0<angle_degrees<90:raise ValueError('Positive fixed step/angle required')
 slope=math.tan(math.radians(angle_degrees));bounds=np.asarray(bounds,float);xs=np.arange(math.floor(bounds[0]/step)*step,math.ceil(bounds[2]/step)*step+step*.5,step);ys=np.arange(math.floor(bounds[1]/step)*step,math.ceil(bounds[3]/step)*step+step*.5,step);X,Y=np.meshgrid(xs,ys);xy=np.column_stack([X.ravel(),Y.ravel()]);inside=np.asarray(shapely.covers(domain,shapely.points(xy)));nodeids=np.flatnonzero(inside);pts=xy[nodeids];lookup=np.full(len(xy),-1,np.int64);lookup[nodeids]=np.arange(len(nodeids));n=len(pts);U=upper_envelope(caps,pts,slope);adj=[[]for _ in range(n)];ny,nx=X.shape
 for dy,dx in [(0,1),(1,0),(1,1),(1,-1)]:
  rr,cc=np.indices((ny,nx));rr=rr.ravel();cc=cc.ravel();r2=rr+dy;c2=cc+dx;ok=(r2>=0)&(r2<ny)&(c2>=0)&(c2<nx);ii=rr[ok]*nx+cc[ok];jj=r2[ok]*nx+c2[ok];ok=(lookup[ii]>=0)&(lookup[jj]>=0);ii,jj=ii[ok],jj[ok];u,v=lookup[ii],lookup[jj];segments=shapely.linestrings(np.stack([xy[ii],xy[jj]],axis=1));valid=np.asarray(shapely.covers(domain,segments));cost=slope*step*math.hypot(dx,dy)
  for i,j in zip(u[valid],v[valid]):adj[int(i)].append((int(j),cost));adj[int(j)].append((int(i),cost))
 A=np.full(n,np.inf);pred=np.full(n,-1,np.int64);roots=np.full((n,2),np.nan);heap=[];initial=np.full(n,np.inf);validseed=np.zeros(n,bool)
 if not bank.is_empty and n:
  seeds=shapely.shortest_line(shapely.points(pts),bank);q=np.asarray(shapely.get_coordinates(shapely.get_point(seeds,1))).reshape(n,2);initial=base_z+np.linalg.norm(pts-q,axis=1)*slope;validseed=np.asarray(shapely.covers(shapely.union_all([domain,bank]),seeds))&(initial<=U)
  for i in np.flatnonzero(validseed):A[i]=initial[i];pred[i]=-2;roots[i]=q[i];heapq.heappush(heap,(A[i],int(i)))
 while heap:
  value,i=heapq.heappop(heap)
  if value!=A[i]:continue
  for j,cost in adj[i]:
   new=value+cost
   if new<A[j]and new<=U[j]:A[j]=new;pred[j]=i;roots[j]=roots[i];heapq.heappush(heap,(new,j))
 return dict(x=xs,y=ys,all_grid_XY=xy,node_flat_indices=nodeids,node_XY=pts,arrival=A,upper_envelope=U,predecessor_node=pred,root_XY=roots,initial_seed_arrival=initial,valid_direct_seed=validseed,whole_segment_upper_slack_lowerbound=U-A)

def scalar_field(graph,domain,caps,*,base_z,top_z,XY_step_mm,Z_step_mm,angle_degrees):
 """Raw MC field; caller saves arrays and rejects active outer boundaries."""
 slope=math.tan(math.radians(angle_degrees));xy=graph['all_grid_XY'];shape=(len(graph['y']),len(graph['x']));A=np.full(len(xy),top_z+100.);A[graph['node_flat_indices']]=graph['arrival'];A[~np.isfinite(A)]=top_z+100.;A=A.reshape(shape);U=upper_envelope(caps,xy,slope).reshape(shape);sd=signed_distance(domain,xy).reshape(shape);zs=np.arange(base_z-Z_step_mm/2,top_z+2*Z_step_mm,Z_step_mm)
 field=np.asarray([np.minimum.reduce([z-A,U-z,sd,np.full(shape,z-base_z),np.full(shape,top_z-z)])for z in zs],np.float32)
 boundaries=[field[0],field[-1],field[:,0],field[:,-1],field[:,:,0],field[:,:,-1]]
 return dict(field=field,z=zs,arrival_grid=A,upper_grid=U,nonnegative_boundary_counts=[int((q>=0).sum())for q in boundaries])

def raw_marching_mesh(field,x,y,z,*,XY_step_mm,Z_step_mm):
 """No repair/face deletion: every MC vertex/face is returned unchanged."""
 v,f,_,_=marching_cubes(field,0.,spacing=(Z_step_mm,XY_step_mm,XY_step_mm),allow_degenerate=True)
 return v[:,[2,1,0]]+[x[0],y[0],z[0]],f


def append_negative_top_air_plane(field,z,*,top_z,Z_step_mm):
 """Close an existing capped last-zero plane without changing any old sample.

 All values on the last old plane must be nonpositive; its level0 samples
 already define the cap. Strictly negative outside padding cannot introduce
 new positive stock. This is only saved-field recovery, not a mesh repair.
 """
 field=np.asarray(field);z=np.asarray(z)
 if field.ndim!=3 or len(z)!=len(field)or Z_step_mm<=0 or np.any(field[-1]>0):raise ValueError('Capped nonpositive last plane and positive spacing required')
 new_z=float(z[-1]+Z_step_mm)
 if not new_z>top_z:raise ValueError('Next fixed grid plane must be outside top')
 plane=np.minimum(field[-1],np.float32(top_z-new_z))
 return np.concatenate([field,plane[None]],axis=0),np.r_[z,new_z]
