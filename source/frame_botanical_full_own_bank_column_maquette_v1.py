"""One authorized exact fullcurrent1401-bank column maquette; unchanged source/PL, no3DsourceCSG."""
from pathlib import Path
import argparse,json,hashlib,time,resource
import numpy as np,shapely,manifold3d as m
from shapely.geometry import Polygon,LineString,Point
import frame_wholeform_facet_underroot_v6 as h

def b(p):
 p=Path(p).absolute();d=hashlib.sha256()
 with p.open('rb')as f:
  for q in iter(lambda:f.read(1024**2),b''):d.update(q)
 return dict(path=str(p),sha256=d.hexdigest())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(config):
 T=time.monotonic();k=json.loads(Path(config).read_text());O=Path(k['output']);assert not O.exists();O.mkdir();save(O/'RAW-ENTRY-BEFORE-ASSERTIONS.json',dict(config=b(config),producer=b(__file__),inputs=k))
 for ref in k['bindings']:assert b(ref['path'])==ref
 B=shapely.from_wkb(Path(k['footprint']['path']).read_bytes());parts=list(shapely.get_parts(B));componentraw=[]
 # Preserve every literal contour/cap/fan/raw face before helper's local solid validation.
 for i,q in enumerate(parts):
  if q.geom_type!='Polygon':raise ValueError('Nonareal component retained; stop no filter')
  xy,f,boundary,proof=h.complete_cap(q);xy,f,boundary,copies=h.split_boundary_fans(xy,f,boundary);n=len(xy);v=np.concatenate((np.c_[xy,np.full(n,k['Z_bottom'])],np.c_[xy,np.full(n,k['Z_top'])]));side=np.concatenate((np.c_[boundary[:,0],boundary[:,1],boundary[:,1]+n],np.c_[boundary[:,0],boundary[:,1]+n,boundary[:,0]+n])).astype(np.uint64);faces=np.concatenate((f[:,::-1],f+n,side));path=O/('RAW-INPUT-COMPONENT-'+str(i)+'-ALL-FACES.npz');np.savez_compressed(path,vertices=v,faces=faces,xy=xy,cap_faces=f,boundary=boundary);componentraw.append(dict(component=i,area_mm2=q.area,geometry_WKB_hex=q.wkb_hex,raw=b(path),cap_identity_proof=proof,coincident_fan_copies=copies))
 save(O/'RAW-ALL-INPUT-COMPONENTS-FACES-PROVENANCE.json',componentraw)
 column=h.extrude_polygon(B,k['Z_bottom'],k['Z_top']-k['Z_bottom']);mm=column.to_mesh64();v=np.asarray(mm.vert_properties)[:,:3];f=np.asarray(mm.tri_verts);p=O/'ACTUAL-FULL-CURRENT1401-BANK-COLUMN-UNAPPROVED.npz';np.savez_compressed(p,vertices=v,faces=f);raw=dict(mesh=b(p),status=str(column.status()),vertices=len(v),faces=len(f),volume_mm3=column.volume(),bounds=[v.min(0).tolist(),v.max(0).tolist()]);save(O/'RAW-ACTUAL-MESH-BEFORE-ASSERTIONS.json',raw)
 assert column.status()==m.Error.NoError
 cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);zero=np.flatnonzero(np.all(cross==0,axis=1));edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));ue,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True);np.savez_compressed(O/'RAW-ALL-ZERO-FACES-AND-EDGE-INCIDENCES.npz',zero_face_IDs=zero,all_edges=ue,all_counts=counts)
 comps=[]
 for i,c in enumerate(column.decompose()):
  cm=c.to_mesh64();cv=np.asarray(cm.vert_properties)[:,:3];cf=np.asarray(cm.tri_verts);q=O/('ACTUAL-ALL-COMPONENT-'+str(i)+'.npz');np.savez_compressed(q,vertices=cv,faces=cf);comps.append(dict(index=i,mesh=b(q),volume_mm3=c.volume(),bounds=[cv.min(0).tolist(),cv.max(0).tolist()]))
 def geo(name,g):p=O/(name+'.wkb');p.write_bytes(g.wkb);return dict(raw=b(p),empty=g.is_empty,type=g.geom_type,area_mm2=g.area,bounds=list(g.bounds))
 projection=shapely.union_all([Polygon(t[:,:2])for t in v[f]if Polygon(t[:,:2]).area!=0]);same=geo('ALL-ACTUAL-PROJECTION-SYMMETRIC-DIFFERENCE-FROM-FROZEN-BANK',projection.symmetric_difference(B));cfg=json.loads(Path(k['protected_config']['path']).read_text());guards=[]
 for neg in cfg['negative_meshes']:
  z=np.load(neg['mesh']['path']);nv=z['V']if'V'in z else z['vertices'];nf=z['F']if'F'in z else z['faces'];lo=nv.min(0);hi=nv.max(0);sep=bool(v[:,0].max()<lo[0]or v[:,0].min()>hi[0]or v[:,1].max()<lo[1]or v[:,1].min()>hi[1]or v[:,2].max()<lo[2]or v[:,2].min()>hi[2]);hit=Polygon()if sep else projection.intersection(shapely.union_all([Polygon(t[:,:2])for t in nv[nf]]));guards.append(dict(name=neg['name'],input=neg['mesh'],strict_actual_AABB_separation=sep,intersection=geo('ACTUAL-GUARD-'+neg['name'],hit)))
 for neg in cfg['negative_projections']:guards.append(dict(name=neg['name'],input=neg['geometry'],intersection=geo('ACTUAL-GUARD-'+neg['name'],projection.intersection(shapely.from_wkb(Path(neg['geometry']['path']).read_bytes())))))
 pre=json.loads(Path(k['preflight_raw']['path']).read_text());air=[]
 for row in pre['retained_upper_source_AIR']:
  ag=shapely.from_wkb(Path(row['retained_AIR']['raw']['path']).read_bytes());air.append(dict(name=row['name'],z0=row['z0'],z1=row['z1'],fixedAIR=row['retained_AIR'],actual_column_XY_hit=geo('ACTUAL-UNCHANGED-AIR-CONFLICT-'+row['name'],projection.intersection(ag)),appearance_question=True,not_guard_PASS=True))
 # Concatenate tiny PL + actual new ROOT for rendering only; no union, source untouched.
 z=np.load(k['unchanged_PL']['path']);pv=z['vertices'];pf=z['faces'];cv=np.concatenate((pv,v));cf=np.concatenate((pf,f+len(pv)));cp=O/'RAW-PL-AND-FULLBANK-COLUMN-SEPARATE-OPERANDS-NO-UNION.npz';np.savez_compressed(cp,vertices=cv,faces=cf);save(O/'RAW-SCENE-PART-INDEX-AND-POSE-PROVENANCE.json',dict(source=k['source'],source_pose=np.eye(4).tolist(),stock_concat=b(cp),parts=[dict(role='UNCHANGED-PL',source=k['unchanged_PL'],vertex_range=[0,len(pv)],face_range=[0,len(pf)]),dict(role='ONLY-REPLACEMENT-ROOT',source=b(p),vertex_range=[len(pv),len(cv)],face_range=[len(pf),len(cf)])],all_poses_identity=True,source_stock_union=False))
 report=dict(status='ACTUAL-ONE-FULLBANK-COLUMN-MAQUETTE-SAVED-APPEARANCE-HOLD-NO-NATIVE',actual_mesh=raw,all_components=comps,all_input_provenance=b(O/'RAW-ALL-INPUT-COMPONENTS-FACES-PROVENANCE.json'),actual_projection_difference=same,all_hard_guards=guards,hard_guards_all_literal_EMPTY=all(r['intersection']['empty']for r in guards),all12AIR_conflicts=air,AIR_policy_unchanged=True,review=k['finite_AIR_scope_review'],review_not_fullbank_approval=True,exact_source_unchanged=k['source'],exact_PL_unchanged=k['unchanged_PL'],old_root_replaced=k['old_root'],Z=[k['Z_bottom'],k['Z_top']],footprint=k['footprint'],footprint_area_mm2=B.area,prospective_change='Fullcurrent1401 bank including outsideoldD replaces onlytinyroot. OldD remains oldtargetunion, notanatomymask. AllnewAIRconflicts retained for actualformreview.',all_faces_retained=True,zero_face_IDs=zero.tolist(),all_edges_incidence_two=bool(np.all(counts==2)),render_stock_operand=b(cp),scene_provenance=b(O/'RAW-SCENE-PART-INDEX-AND-POSE-PROVENANCE.json'),no_source_global_op=True,no_3D_Boolean_source_or_stock_guard=True,no_native=True,no_render=True,no_index_edit=True,seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);save(O/'RAW-RESULT-BEFORE-FINAL-ASSERTIONS.json',report)
 assert same['empty']and np.all(counts==2)and len(zero)==0
 assert report['hard_guards_all_literal_EMPTY']
 save(O/'REPORT.json',report);print(json.dumps(b(O/'REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);run(p.parse_args().config)
