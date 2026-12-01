"""New installed whole study; complete independent narrow architecture.
Open surroundings and overlapping candidate solids are not a printable master.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-whole-context-v3-2026-11-23';out.mkdir(exist_ok=True);f=.0944206008583691
p=ROOT/'build/botanical-whole-density-control-v1-2026-11-23/source-domain.wkt';domain=shapely.from_wkt(p.read_text());inputs=[p]
contracts=[('FUL',ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('LU',ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json','study_visible_body_projection_px'),('FLR',ROOT/'build/botanical-FLR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FUR',ROOT/'build/botanical-FUR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px')]
polys={};base=domain
for name,p,key in contracts:
 poly=shapely.Polygon(json.loads(p.read_text())[key]);polys[name]=poly;outside=domain.difference(poly);underlap=poly.intersection(outside.buffer(4.0));base=base.difference(poly.difference(underlap));inputs.append(p)
vv=[];faces=[]
for poly in list(base.geoms) if hasattr(base,'geoms') else [base]:
 if poly.is_empty:continue
 loops=[np.asarray(poly.exterior.coords)[:-1]]+[np.asarray(r.coords)[:-1] for r in poly.interiors];pts=[];seg=[];offset=0
 for loop in loops:pts.extend(loop);seg.extend(np.c_[np.arange(len(loop))+offset,np.roll(np.arange(len(loop)),-1)+offset]);offset+=len(loop)
 xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(np.ceil(xmin/2)*2,xmax,2),np.arange(np.ceil(ymin/2)*2,ymax,2));inside=shapely.contains_xy(poly,xx,yy);pts.extend(np.c_[xx[inside],yy[inside]]);data={'vertices':np.asarray(pts),'segments':np.asarray(seg)}
 if poly.interiors:data['holes']=[list(shapely.Polygon(r).representative_point().coords[0]) for r in poly.interiors]
 t=triangle.triangulate(data,'pQ');faces.extend(t['triangles'][:,::-1]+len(vv));vv.extend(t['vertices'])
px=np.asarray(vv);ff=np.asarray(faces);xy=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f]
hp=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(hp);broad=gaussian_filter(h,5.);fine=h-broad;sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1]);z=1.3+.62*(sample(broad)-1.3)+.8*sample(fine);inputs.append(hp)
# Keep complete flower and leaf source bodies distinct from architecture.
up=ROOT/'quality/source-upper-flower-domains-2026-11-23/source-contract.json';upper=json.loads(up.read_text())['flowers'];protected=shapely.union_all([*polys.values(),*[shapely.Polygon(q['complete_visible_footprint_px']) for q in upper]]);inputs.append(up)
protected_d=shapely.distance(shapely.points(px),protected)*f;smooth=lambda x:(lambda q:q*q*(3-2*q))(np.clip(x,0,1));protect=smooth(protected_d/.35)
cy=.188841201717;dy=27.334763948498;off=np.maximum(abs(xy[:,0])-39.137339055794,abs(xy[:,1]-cy)-dy);profile=np.interp(off,[0,.25,.5,.8,1.1,1.4,1.8],[1.65,1.65,2,2.35,2,1.6,1.301]);w=smooth((off+.03)/.03)*smooth((2.4-off)/.6)*protect;z=(1-w)*z+w*np.minimum(z,profile-.06)
items=[];installed={}
for name,rel,dz in [('FUL','build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz',-1.5),('FUL-centre','build/botanical-seedhead-coplanar-patch-v2-2026-11-23/cap-exact-solid.npz',-1.5),('LU','build/botanical-LU-fan-bodies-v23-2026-11-23/body-exact-solid.npz',-1.5),('FLR','build/botanical-FLR-whole-carving-v1-2026-11-23/body-exact-solid.npz',0),('FLR-centre','build/botanical-FLR-granular-centre-v3-2026-11-23/cap-exact-solid.npz',0),('FUR','build/botanical-FUR-whole-carving-v1-2026-11-23/body-exact-solid.npz',0),('FUR-centre','build/botanical-FUR-granular-centre-v3-2026-11-23/cap-exact-solid.npz',0)]:
 p=ROOT/rel;d=np.load(p);v=d['vertices'].copy();v[:,2]+=dz;m=tm.Trimesh(v,d['faces'],process=False);installed[name]=m;np.savez_compressed(out/(name+'-exact.npz'),vertices=v,faces=d['faces']);items.append((m,np.array([.6]*3)));inputs.append(p)
# Continue only source-contact surroundings under the candidate body. No
# floor follows free petals over the mat/exterior. The 4px interval is an
# authored concealed contact proposal, not a source-proven root/tolerance.
for name,poly in polys.items():
 inside=shapely.covers(poly,shapely.points(px));ids=np.flatnonzero(inside)
 if len(ids):
  m=installed[name];nearest=cKDTree(m.vertices[:,:2]).query(xy[ids],k=16)[1];lower=m.vertices[nearest,2].min(1);z[ids]=np.minimum(z[ids],lower+.12)
v=np.c_[xy,z];np.savez_compressed(out/'surroundings-open-exact.npz',vertices=v,faces=ff);sur=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False);items.insert(0,(sur,np.array([.6]*3)))
p=ROOT/'build/botanical-uncut-architecture-v1-2026-11-23/rim-exact-solid.npz';d=np.load(p);rim=tm.Trimesh(d['vertices'],d['faces'],process=False);items.append((rim,np.array([.6]*3)));inputs.append(p)
p=ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl';mat=tm.load(p,process=False);items.append((mat,np.array([.72]*3)));inputs.append(p)
for name,e,a,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=170);ii=[(m,np.array([.13]*3) if material and k<len(items)-1 else (np.array([.6]*3) if material else color)) for k,(m,color) in enumerate(items)];render(ax,ii,e,a,width=1600,light_direction=light);ax.set_title('Whole context3 · OPEN/UNJOINED · UNAPPROVED');fig.tight_layout();fig.savefig(out/(name+'.png'));plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED OPEN WHOLE INSTALLATION, not connected printable master; no claimed completehistorical/sculpturalpass','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'construction':'Full source-domain carving surroundings, full existing narrow sight architecture independently swept without any floral/rastercuts. Source-field profile surroundings lowered beneath genuine rim only outside complete FUL/FLR/FUR/companion/LU bodies. Whole sourceflowers protected before architecture posing. Root contactunderlap onlywhere other actual sourcecarving exists within4px, NEVER full free petal floor; contactfieldtoplimited tobodylower+.12mm. Explicit authored concealed contactproposal, no recoveredhiddenroot claim. Bodyreverse/edgevalidationpending. Separate matte mat remains actualexistingpart.','installation':'FUL52 and repairedcentre2 +LU23 rigidZ−1.5mm, completeownFLRbody1 and FURbody1 in ownwholefieldpose, ownnewgranularcap3 each. BLRbud/companion/shells/otherbranches still source-specific field; anatomy under independentreview and not automatically passed.','printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
