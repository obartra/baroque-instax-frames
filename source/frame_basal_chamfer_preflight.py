"""Read-only actual contour/stock audit for a standard outer basal chamfer.

No solid cutter, candidate, source change, native job, or approval is produced.
All exact-vertical source-wall components and complete return caps are retained.
"""
from pathlib import Path
import argparse,json,hashlib,time,signal
import numpy as np
import shapely
from shapely.geometry import Polygon,LineString
from shapely import wkt
from shapely.ops import unary_union
import trimesh
from manifold3d import Manifold,Mesh64

def binding(p):
 p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(b):
 p=Path(b['path']);assert binding(p)==b,'Frozen input differs';return p

def outer_inset(plan,width):
 """Inset every component's outer boundary only; original holes stay unchanged."""
 pieces=list(plan.geoms)if plan.geom_type=='MultiPolygon'else[plan];out=[]
 for p in pieces:
  assert p.geom_type=='Polygon'and p.is_valid
  q=Polygon(p.exterior).buffer(-width,join_style=2)
  for hole in p.interiors:q=q.difference(Polygon(hole))
  out.append(q)
 return unary_union(out)

def actual_section(m,z):
 loops=[np.array(p)for p in m.slice(z).to_polygons()];plan=Polygon()
 for p in loops:
  q=Polygon(p);assert q.is_valid,'Invalid exported actual section; preserve rather than repair';plan=plan.symmetric_difference(q)
 assert plan.is_valid;return plan,loops

def run(config,out):
 start=time.monotonic();k=json.loads(config.read_text());out.mkdir(exist_ok=False)
 def timeout(*args):raise TimeoutError('ONE readonly complete-region60second cap')
 signal.signal(signal.SIGALRM,timeout);signal.alarm(60)
 source=checked(k['source']);frontp=checked(k['current_front']);c=json.loads(checked(k['r29_config']).read_text());bank=wkt.loads(json.loads(checked(k['existing_bank']).read_text())['plans']['actual_existing_bank_wkt'])
 artifacts=json.loads(checked(k['r29_handoff']).read_text())['artifacts'];returnplans=[]
 for row in c['anatomical_rooted_returns']:
  rec=artifacts['Anatomical-Return-'+row['id']];path=checked({x:rec[x]for x in ['path','sha256']})
  with np.load(path,allow_pickle=False)as q:rv=q['vertices'];rf=q['faces']
  polygons=shapely.polygons(rv[rf][:,:,:2]);returnplans.append(shapely.union_all(polygons[shapely.area(polygons)>0]))
 protected_returns=unary_union(returnplans);bank=bank.union(protected_returns)
 with np.load(source,allow_pickle=False)as z:v=z['vertices'].copy();f=z['faces'].astype(np.int64)
 assert np.isfinite(v).all();wallids=[];stackedids=[];upids=[]
 for off in range(0,len(f),30000):
  ids=np.arange(off,min(off+30000,len(f)));tri=v[f[ids]];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);assert np.isfinite(cross).all();vertical=(cross[:,2]==0)&np.any(cross[:,:2]!=0,axis=1);wallids.extend(ids[vertical].tolist());stacked=np.any(np.stack([np.all(tri[:,i,:2]==tri[:,j,:2],axis=1)&(tri[:,i,2]!=tri[:,j,2])for i,j in [(0,1),(1,2),(2,0)]]),axis=0);stackedids.extend(ids[stacked].tolist());upids.extend(ids[cross[:,2]>0].tolist())
 wallids=np.array(wallids,dtype=np.int64);stackedids=np.array(stackedids,dtype=np.int64);upids=np.array(upids,dtype=np.int64)
 assert len(wallids),'No exact vertical wall family; do not infer wall identity from an angle threshold'
 mesh=trimesh.Trimesh(v,f[wallids],process=False);components=trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(wallids)),engine='scipy');rows=[];needed=[]
 for i,ids in enumerate(components):
  fi=wallids[ids];co=v[f[fi]];centers=co.mean(1);outside=~shapely.covers(bank,shapely.points(centers[:,:2]));seed=bool(co[:,:,2].min()<=k['source_bed_mm']);row=dict(id=i,all_source_face_ids=fi.tolist(),faces=len(fi),bounds_mm=[co.min((0,1)).tolist(),co.max((0,1)).tolist()],bed_seeded=seed,face_centroids_outside_declared_old_bank=int(outside.sum()),scope='Complete exact-vertical connected facet family, not automatic anatomical owner; approximate-normal walls are not silently folded into it.')
  if seed and outside.any():needed.append(row)
  rows.append(row)
 assert needed,'No bed-connected outer wall outside protected bank; no arbitrary cut height'
 H=max(x['bounds_mm'][1][2]for x in needed);slope=float(np.tan(np.deg2rad(k['angle_above_bed_deg'])));width=H/slope
 with np.load(frontp,allow_pickle=False)as z:fv=z['vertices'].copy();ff=z['faces'].copy()
 m=Manifold(Mesh64(np.array(fv,dtype=np.float64,copy=True,order='C'),np.array(ff,dtype=np.uint64,copy=True,order='C')));assert str(m.status())=='Error.NoError'
 base,loops=actual_section(m,k['actual_current_bed_section_mm']);inset=outer_inset(base,width);retained=unary_union([inset,bank]);strip=base.difference(retained)
 # At a fixed course, the standard bevel retains the grown inset+protected bank.
 # Complete cap plans queried here: no selected ray or center replaces a cap.
 caprows=[]
 for r in c['anatomical_rooted_returns']:
  ramp=r['ramp'];target=np.array(ramp['target_xy']);root=np.array(ramp['root_xy']);u=(target-root)/np.linalg.norm(target-root);side=np.array([-u[1],u[0]]);center=target-.04*u;half=ramp['target_width_mm']/2;cap=Polygon([center-.04*u-half*side,center+.04*u-half*side,center+.04*u+half*side,center-.04*u+half*side]);z=ramp['target_top_z_mm']-ramp['target_thickness_mm']
  grow=max(0,float(z))/slope;keep=retained.buffer(grow,join_style=2);raw=cap.difference(keep)
  caprows.append(dict(id=r['id'],cap_z_mm=z,complete_cap=cap.wkt,complete_cap_top_mm=ramp['target_top_z_mm'],complete_source_parent_plan=r['source_complete_parent_WKT'],possible_chamfer_removal=raw.wkt,possible_chamfer_removal_area_mm2=float(raw.area),complete_cap_empty_difference=bool(raw.is_empty)))
 sections=[]
 for z in [0.2,0.36,0.92,1.7320508075688772,3.,5.]:
  material,rawloops=actual_section(m,z);keep=retained.buffer(z/slope,join_style=2);risk=material.difference(keep)if z<H else Polygon();sections.append(dict(z_mm=z,all_actual_section=material.wkt,possible_removed_section=risk.wkt,possible_removed_area_mm2=float(risk.area),all_actual_hole_count=sum(len(p.interiors)for p in (material.geoms if material.geom_type=='MultiPolygon'else[material]))))
 # Located surface counterexamples only. A clear result cannot prove full skin.
 witnessids=[];witnesspoints=[];heights=[]
 for off in range(0,len(upids),20000):
  ids=upids[off:off+20000];tri=v[f[ids]];cent=tri.mean(1);points=shapely.points(cent[:,:2]);d=shapely.distance(points,retained);h=np.minimum(H,d*slope);inside=shapely.covers(base,points);hit=inside&(cent[:,2]<h)
  witnessids.extend(ids[hit].tolist());witnesspoints.extend(cent[hit].tolist());heights.extend(h[hit].tolist())
 np.savez_compressed(out/'ALL-ACTUAL-WALL-AND-SURFACE-WITNESSES.npz',vertical_source_face_ids=wallids,stacked_XY_source_face_ids=stackedids,all_upward_source_face_ids=upids,removed_surface_witness_face_ids=np.array(witnessids,dtype=np.int64),removed_surface_witness_full_triangles=v[f[np.array(witnessids,dtype=np.int64)]],removed_surface_witness_points=np.asarray(witnesspoints).reshape(-1,3),proposed_cut_ceiling_at_witness=np.array(heights))
 report=dict(status='ACTUAL_COMPLETE_REGION_FEASIBILITY_ONLY_NO_BODY',config=binding(config),producer=binding(__file__),seconds=time.monotonic()-start,source=k['source'],current_front=k['current_front'],source_counts=dict(vertices=len(v),faces=len(f),exact_vertical_facets=len(wallids),stacked_XY_facets=len(stackedids),upward_facets=len(upids)),complete_vertical_families=rows,derived_single_standard_chamfer=dict(angle_above_bed_deg=k['angle_above_bed_deg'],height_mm=H,bed_inset_mm=width,derivation='Highest actual vertex of complete exact-vertical bed-seeded wall families outside existing declared mat/rail/root bank. This maximal full-family audit is not adopted as design.'),whole_base_plan=base.wkt,whole_base_components=len(base.geoms)if base.geom_type=='MultiPolygon'else 1,whole_base_area_mm2=base.area,whole_base_holes=sum(len(p.interiors)for p in(base.geoms if base.geom_type=='MultiPolygon'else[base])),outer_only_inset=inset.wkt,whole_protected_bank=bank.wkt,retained_bed_plan=retained.wkt,complete_possible_bed_removed_plan=strip.wkt,possible_bed_removed_area_mm2=strip.area,all_actual_return_footprints_protected=protected_returns.wkt,complete_return_caps=caprows,actual_fixed_sections=sections,actual_removed_upper_surface_centroid_witness_count=len(witnessids),surface_witness_scope='Any hit is an actual supplied facet-point geometric conflict. Absence is NOT whole upper-skin proof; raw float normal signs classify diagnostics only. Primary flower/cup ownership still requires visual anatomy.',witness_arrays=binding(out/'ALL-ACTUAL-WALL-AND-SURFACE-WITNESSES.npz'),no_body_native_or_approval=True,limits=['No Boolean fullsource/cutter or changed candidate built. Exact current room/hardware/mat/rail remain unchanged inputs.','All source wall components, full caps, and complete actual fixed sections retained. Six finite sections do not certify allZ.','Useful old bank preserved; outside newly completed R29 heel is analyzed, not automatically protected as a whole plaque.','No angle/height/width search. Standard bevel uses morphology of complete outer contours, with protected-bank blending; constructor feasibility/upper appearance is separate.'])
 (out/'REPORT.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(dict(seconds=report['seconds'],source_counts=report['source_counts'],wall_families=len(rows),bed_seeded_outer_families=len(needed),one_chamfer=report['derived_single_standard_chamfer'],cap_conflicts=[r['id']for r in caprows if not r['complete_cap_empty_difference']],surface_witnesses=len(witnessids),bed_removed_mm2=strip.area),indent=2));signal.alarm(0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.config.resolve(),a.output.resolve())
