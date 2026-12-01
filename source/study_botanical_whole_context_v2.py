"""Installed OPEN source-specific composition proposal; not a printable master.

The front-facing flower and LU controls are installed in the complete dense
source-derived surroundings. All adaptation, extraction and rigid placement
are explicit. Their local reviews do not approve this new whole composition.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

OUT=ROOT/'build/botanical-whole-context-v2-2026-11-23';OUT.mkdir(exist_ok=True)
domainpath=ROOT/'build/botanical-whole-density-control-v1-2026-11-23/source-domain.wkt';domain=shapely.from_wkt(domainpath.read_text())
f=.0944206008583691
fp=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json';lp=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json'
ful=shapely.Polygon(json.loads(fp.read_text())['study_visible_body_projection_px']);lu=shapely.Polygon(json.loads(lp.read_text())['study_visible_body_projection_px'])
base=domain.difference(ful.union(lu))
parts=list(base.geoms) if hasattr(base,'geoms') else [base]
vv=[];faces=[]
for poly in parts:
 if poly.is_empty:continue
 loops=[np.asarray(poly.exterior.coords)[:-1]]+[np.asarray(r.coords)[:-1] for r in poly.interiors]
 pts=[];segments=[];offset=0
 for q in loops:
  pts.extend(q);segments.extend(np.c_[np.arange(len(q))+offset,np.roll(np.arange(len(q)),-1)+offset]);offset+=len(q)
 xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(np.ceil(xmin/2)*2,xmax,2),np.arange(np.ceil(ymin/2)*2,ymax,2));inside=shapely.contains_xy(poly,xx,yy);pts.extend(np.c_[xx[inside],yy[inside]])
 holes=[]
 for ring in poly.interiors:
  q=shapely.Polygon(ring).representative_point();holes.append([q.x,q.y])
 data={'vertices':np.asarray(pts),'segments':np.asarray(segments)}
 if holes:data['holes']=holes
 t=triangle.triangulate(data,'pQ');faces.extend(t['triangles'][:,::-1]+len(vv));vv.extend(t['vertices'])
px=np.asarray(vv);ff=np.asarray(faces);xy=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f]
hp=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(hp);broad=gaussian_filter(h,5.);fine=h-broad
sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1])
z=1.3+.62*(sample(broad)-1.3)+.8*sample(fine)
# Reauthor only the existing narrow sight profile to its specified miniature
# section. Protect complete source flower bodies, no circular tip masks.
flowers=json.loads((ROOT/'build/volumetric-botanical-v19-2026-11-22/source-flower-boundaries.json').read_text())['flowers']
protected=shapely.union_all([shapely.Polygon(q['outline_px']) for q in flowers])
protected_distance=shapely.distance(shapely.points(px),protected)*f
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))
protect=smooth(protected_distance/.35)
cy=.188841201717;dy=27.334763948498
off=np.maximum(abs(xy[:,0])-39.137339055794,abs(xy[:,1]-cy)-dy)
profile=np.interp(off,[0,.25,.5,.8,1.1,1.4,1.8],[1.65,1.65,2,2.35,2,1.6,1.301])
weight=smooth((off+.03)/.03)*smooth((2.4-off)/.6)*protect
z=(1-weight)*z+weight*profile
v=np.c_[xy,z];np.savez_compressed(OUT/'surroundings-open-exact.npz',vertices=v,faces=ff);display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False)
items=[(display,np.array([.60]*3))];inputs=[domainpath,fp,lp,hp]
for name,rel in [('FUL-body','build/botanical-FUL-edge-turns-v49-2026-11-23/body-exact-solid.npz'),('FUL-centre','build/botanical-FUL-edge-turns-v49-2026-11-23/cap-exact-solid.npz'),('LU','build/botanical-LU-fan-bodies-v22-2026-11-23/body-exact-solid.npz')]:
 p=ROOT/rel;d=np.load(p);v=d['vertices'].copy();v[:,2]-=1.5;m=tm.Trimesh(v,d['faces'],process=False);np.savez_compressed(OUT/(name+'-exact.npz'),vertices=v,faces=d['faces']);items.append((m,np.array([.60]*3)));inputs.append(p)
matp=ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl';mat=tm.load(matp,process=False);items.append((mat,np.array([.72]*3)));inputs.append(matp)
for name,e,a,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=160);ii=[(m,np.array([.13]*3) if material and k<len(items)-1 else (np.array([.60]*3) if material else color)) for k,(m,color) in enumerate(items)]
 render(ax,ii,e,a,width=1400,light_direction=light);ax.set_title('Installed whole carving study · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/(name+'.png'));plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED OPEN WHOLE COMPOSITION, not final master or valid connected solid','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'surroundings':'Full source-domain ring minus exact declared complete FUL/LU visible study domains, every remaining polygon retained, grid2px plus all source contour vertices. Whole broad field pose scaled.62 about1.3mm; fine residual.8. New miniature depth choices, not recovered anatomy.','architecture':'Existing1.8mm source sight-profile band rebuilt to declared bead/cove values with.6mm outer blending. Complete source flower domains excluded with.35mm smooth falloff. No duplicate rim, new XY band, clipping of petals or added bottom extensions. All actual triangles new/unapproved.','installation':'FUL49 exact closed body and centre, LU22 exact closed body rigidly translated−1.5mmZ only into posed surroundings. This new whole assembly has not been unioned; contact gaps/interference/root relationships must be independently inspected. Isolated flower bounded pass does not approve installation.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
