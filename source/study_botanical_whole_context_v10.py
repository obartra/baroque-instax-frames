"""OPEN diagnostic installation of exact current candidates. Not printable."""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm,shapely,triangle
import matplotlib.tri as mtri
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-whole-context-v10-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
inputs=[]
def j(rel):
 p=ROOT/rel;inputs.append(p);return json.loads(p.read_text())
base=shapely.from_wkt((ROOT/'build/botanical-whole-context-v9-2026-11-23/source-domain-precision-v5.wkt').read_text());inputs.append(ROOT/'build/botanical-whole-context-v9-2026-11-23/source-domain-precision-v5.wkt')
contracts=[('FUR','build/botanical-FUR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FLR','build/botanical-FLR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FUT','build/botanical-FUT-medium-left-pose-v6-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('LM','quality/author-LM-receiving-whole-a1-2026-11-23/source-ownership-proposal.json','whole_visible_gathering_projection_px')]
polys={name:shapely.Polygon(j(rel)[key])for name,rel,key in contracts}
c=j('quality/author-CL-whole-group-a1-2026-11-23/source-ownership-proposal-v2.json');polys['CL']=shapely.Polygon(c['whole_visible_group_projection_px']).difference(shapely.union_all([shapely.Polygon(q['visible_projection_px'])for q in c['ground_interstices']]))
b=j('quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json');polys['BLR']=shapely.Polygon(next(x for x in b['organs'] if x['id']=='BLR')['proposed_closed_visible_body_study_projection_px'])
# Whole existing surroundings are removed within explicit source-owned study
# bodies; no blanket4px hidden underlap at free petal margins. Source polygons
# are not proof of hidden anatomy. Result remains openly unjoined study.
new=base.difference(shapely.union_all(list(polys.values())));raw=new
new=shapely.set_precision(new,1e-5,mode='valid_output').intersection(base)
(O/'old-domain.wkt').write_text(base.wkt);(O/'source-domain.wkt').write_text(new.wkt);(O/'precision-difference.wkt').write_text(raw.symmetric_difference(new).wkt)
vv=[];faces=[]
for p in list(new.geoms)if hasattr(new,'geoms')else[new]:
 if p.is_empty or p.geom_type!='Polygon':continue
 loops=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1]for r in p.interiors];pts=[];seg=[];off=0
 for loop in loops:pts.extend(loop);seg.extend(np.c_[np.arange(len(loop))+off,np.roll(np.arange(len(loop)),-1)+off]);off+=len(loop)
 xmin,ymin,xmax,ymax=p.bounds;xx,yy=np.meshgrid(np.arange(np.ceil(xmin/2)*2,xmax,2),np.arange(np.ceil(ymin/2)*2,ymax,2));inside=shapely.contains_xy(p,xx,yy);pts.extend(np.c_[xx[inside],yy[inside]]);d={'vertices':np.array(pts),'segments':np.array(seg)}
 if p.interiors:d['holes']=[list(shapely.Polygon(r).representative_point().coords[0])for r in p.interiors]
 t=triangle.triangulate(d,'pQ');faces.extend(t['triangles'][:,::-1]+len(vv));vv.extend(t['vertices'])
px=np.array(vv);ff=np.array(faces);lattice=np.rint(px*1e5).astype('i8');assert abs(px-lattice/1e5).max()<1e-8
uniq,inv=np.unique(lattice,axis=0,return_inverse=True);px=uniq/1e5;ff=inv[ff];a=uniq[ff[:,1]]-uniq[ff[:,0]];b=uniq[ff[:,2]]-uniq[ff[:,0]];assert np.all(a[:,0]*b[:,1]-a[:,1]*b[:,0]!=0)
p=ROOT/'build/botanical-whole-context-v9-2026-11-23/surroundings-open-exact.npz';inputs.append(p);old=np.load(p);v=old['vertices'];f=old['faces'];oldpx=np.c_[v[:,0]/F+627,628-v[:,1]/F]
# Actual original piecewise linear field, not source re-sampling/re-solving.
tri=mtri.Triangulation(oldpx[:,0],oldpx[:,1],f[:,::-1]);interp=mtri.LinearTriInterpolator(tri,v[:,2]);z=interp(px[:,0],px[:,1]);missing=np.ma.getmaskarray(z);fallback=[]
for delta in [(1e-7,0),(-1e-7,0),(0,1e-7),(0,-1e-7),(1e-6,0),(-1e-6,0),(0,1e-6),(0,-1e-6)]:
 ids=np.flatnonzero(missing)
 if not len(ids):break
 zz=interp(px[ids,0]+delta[0],px[ids,1]+delta[1]);ok=~np.ma.getmaskarray(zz);z[ids[ok]]=zz[ok];fallback.extend([{'id':int(i),'source_xy':px[i].tolist(),'query_offset_px':delta}for i in ids[ok]]);missing=np.ma.getmaskarray(z)
np.savez_compressed(O/'outside-field-query-diagnostic.npz',source_xy=px[missing])
# Four precision-boundary points only: evaluate exact nearest actual triangle
# when separation is <=3e-6 sourcepx. Never extend a field across a bay.
if missing.any():
 from shapely.ops import nearest_points
 pp=shapely.polygons(oldpx[f]);tree=shapely.STRtree(pp)
 for k in np.flatnonzero(missing):
  pt=shapely.Point(px[k]);i=int(tree.nearest(pt));dist=pt.distance(pp[i]);assert dist<=3e-6,(px[k],dist)
  q=np.array(nearest_points(pt,pp[i])[1].coords[0]);t=oldpx[f[i]];bary=np.linalg.solve(np.column_stack([t[1]-t[0],t[2]-t[0]]),q-t[0]);bary=np.maximum([1-bary.sum(),*bary],0);bary/=bary.sum();z[k]=bary@v[f[i],2]
  fallback.append({'id':int(k),'source_xy':px[k].tolist(),'actual_source_query':q.tolist(),'native_old_face':i,'distance_px':dist,'bounded_precision_boundary_projection':True})
missing=np.ma.getmaskarray(z);assert not missing.any(),'uncovered field, no generalnearestfill'

vv=np.c_[(px[:,0]-627)*F,(628-px[:,1])*F,np.asarray(z)];np.savez_compressed(O/'surroundings-open-exact.npz',vertices=vv,faces=ff)
items=[('surroundings',tm.Trimesh(vv,np.vstack([ff,ff[:,::-1]]),process=False))]
parts=[('FUL','build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz',-1.5),('FUL-centre','build/botanical-seedhead-coplanar-patch-v2-2026-11-23/cap-exact-solid.npz',-1.5),('LU','build/botanical-LU-feeding-pose-v35-2026-11-23/body-exact-solid.npz',0),('FUT','quality/author-FUT-upper-hierarchy-a6-2026-11-23/frozen-build/body-exact-solid.npz',0),('FUT-centre','quality/author-FUT-upper-hierarchy-a6-2026-11-23/frozen-build/centre-exact-solid.npz',0),('FUR','build/botanical-FUR-selective-whole-grains-r13-2026-11-23/body-exact-solid.npz',0),('FUR-centre','build/botanical-FUR-selective-whole-grains-r13-2026-11-23/centre-exact-solid.npz',0),('FLR','build/botanical-FLR-radial-root-r14-2026-11-23/FLR-body-root-r14-exact.npz',0),('FLR-centre','build/botanical-FLR-radial-root-r14-2026-11-23/FLR-centre-r14-exact.npz',0),('BLR','build/botanical-BLR-enclosing-shell-r10-2026-11-23/whole-exact-solid.npz',0),('LM','quality/author-LM-complete-C-sections-a2b-2026-11-23/LM2-whole-exact.npz',0),('CL','build/botanical-CL-complete-faces-v19-2026-11-23/body-exact-solid.npz',0),('rim','build/botanical-uncut-architecture-v1-2026-11-23/rim-exact-solid.npz',0)]
for name,rel,dz in parts:
 p=ROOT/rel;inputs.append(p);d=np.load(p);v=d['vertices'].copy();v[:,2]+=dz;m=tm.Trimesh(v,d['faces'],process=False);items.append((name,m));np.savez_compressed(O/(name+'-exact.npz'),vertices=v,faces=d['faces'])
p=ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl';inputs.append(p);items.append(('mat',tm.load(p,process=False)))
meta={'status':'UNAPPROVED WORK IN PROGRESS; OPEN/UNJOINED actual candidates, not a printable master or user approval request','printed':False,'parts':[{'name':n,'input':r,'installed_dz_mm':z}for n,r,z in parts],'inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in inputs],'construction':'Subset of exactwhole9 surroundings domain and actual PL height; explicit whole-source study ownership cuts, no blanketunderlap/pad/skirt. New triangulation, unchangedpriorPL sculpturalfield outsidecuts subject to bounded boundaryqueries. Existing complete narrow rim retained uncut. Candidate bodies unchanged; FUL rigid−1.5 only. Display doubles openfield faces only; not a physicalreverse. Contextcontacts/joins/neighbor sourceownership still unapproved. CL19/LM2/FLR14centre/FUTA6/BLR10 knownpending or REVISE; FUR13 isolatedboundedpass not fullmasterpass.','precision_difference_px2':raw.symmetric_difference(new).area,'new_domain_outside_old_px2':new.difference(base).area,'bounded_boundary_queries':fallback}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('assembled',sum(len(m.faces)for _,m in items),'triangles',len(fallback),'boundaryqueries',flush=True)
for name,e,az,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False),('reverse-rake',90,-90,[-.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=155);ii=[(m,np.array([.72]*3)if n=='mat'else np.array([.13]*3)if material else np.array([.6]*3))for n,m in items];render(ax,ii,e,az,width=1450,light_direction=light);ax.set_title('Botanical whole10 · WORK IN PROGRESS · OPEN/UNJOINED');fig.tight_layout();fig.savefig(O/(name+'.png'));plt.close(fig);print(name,flush=True)
