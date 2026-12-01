"""Immutable-front trial with a triangle-based one-sided carved reverse.

Continuous triangle/edge extrema are evaluated at declared reverse-grid points.
Interpolation and edge taper mean radius is NOT a certified normal minimum.
No visible front, face winding, or source-side seam vertex is changed.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-triangle-back-v50-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'quality/manufacturing-FUL-field-composition-v48-2026-11-23/V49-immutable-final-front-surface.npz';d=np.load(p);front=tm.Trimesh(d['vertices'],d['faces'],process=False)
c=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json';edge=np.asarray(json.loads(c.read_text())['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
cp=ROOT/'build/botanical-FUL-edge-turns-v49-surface-2026-11-23/FUL-authored-middle.npz';coarse=np.load(cp);cv=coarse['vertices'];cf=coarse['faces'];cd=shapely.distance(shapely.points(cv[:,:2]),poly.boundary);fd=shapely.distance(shapely.points(front.vertices[:,:2]),poly.boundary)
# Subdivided pinned interiors occupy the exact original planes. Keep the
# original interior planes and all dense final triangles near the authored
# margin, with an overlapping band. This is only an envelope accelerator;
# the actual output retains every dense immutable front triangle.
ct=cv[cf[np.min(cd[cf],axis=1)>.35]];ft=front.triangles[np.min(fd[front.faces],axis=1)<.55];tri=np.concatenate([ct,ft]);cent=tri[:,:,:2].mean(1);rad=np.linalg.norm(tri[:,:,:2]-cent[:,None,:],axis=2).max(1);tree=cKDTree(cent)
radius=.90;step=.12;lo=front.bounds[0,:2]-.24;hi=front.bounds[1,:2]+.24;xs=np.arange(lo[0],hi[0]+step,step);ys=np.arange(lo[1],hi[1]+step,step);xx,yy=np.meshgrid(xs,ys);q=np.c_[xx.ravel(),yy.ravel()];near=shapely.distance(shapely.points(q),poly)<.24;ids=np.flatnonzero(near);envelope=np.full(len(q),np.nan)
def extrema(query,triangles):
 a=triangles[:,0];b=triangles[:,1];c=triangles[:,2];e=b[:,:2]-a[:,:2];g=c[:,:2]-a[:,:2];det=e[:,0]*g[:,1]-e[:,1]*g[:,0];dz1=b[:,2]-a[:,2];dz2=c[:,2]-a[:,2];safe=np.where(abs(det)>1e-24,det,np.nan)
 grad=np.c_[(dz1*g[:,1]-dz2*e[:,1])/safe,(e[:,0]*dz2-g[:,0]*dz1)/safe];scale=np.sqrt(1+(grad*grad).sum(1));opt=query-radius*grad/scale[:,None];uv=opt-a[:,:2];alpha=(uv[:,0]*g[:,1]-uv[:,1]*g[:,0])/safe;beta=(e[:,0]*uv[:,1]-e[:,1]*uv[:,0])/safe
 valid=(alpha>=-1e-12)&(beta>=-1e-12)&(alpha+beta<=1+1e-12);plane=a[:,2]+(grad*(query-a[:,:2])).sum(1)-radius*scale;best=np.where(valid,plane,np.inf)
 for ia,ib in [(0,1),(1,2),(2,0)]:
  aa=triangles[:,ia];bb=triangles[:,ib];vec=bb[:,:2]-aa[:,:2];length=np.linalg.norm(vec,axis=1);direction=vec/np.maximum(length[:,None],1e-30);offset=query-aa[:,:2];s0=(offset*direction).sum(1);perp=offset-s0[:,None]*direction;perp2=(perp*perp).sum(1);available=np.sqrt(np.maximum(radius**2-perp2,0));slope=(bb[:,2]-aa[:,2])/np.maximum(length,1e-30);along=np.clip(s0-slope*available/np.sqrt(1+slope*slope),0,length);actual=aa[:,:2]+along[:,None]*direction;dist2=((actual-query)**2).sum(1);good=(perp2<=radius**2)&(dist2<=radius**2)&(length>0);value=aa[:,2]+along*slope-np.sqrt(np.maximum(radius**2-dist2,0));best=np.minimum(best,np.where(good,value,np.inf))
 return best
for start in range(0,len(ids),128):
 ii=ids[start:start+128];nearby=tree.query_ball_point(q[ii],radius+float(rad.max()));counts=np.fromiter(map(len,nearby),int);tt=np.concatenate(nearby);which=np.repeat(np.arange(len(ii)),counts);val=extrema(q[ii][which],tri[tt]);best=np.full(len(ii),np.inf);np.minimum.at(best,which,val);envelope[ii]=best
 if start%5120==0:print('reverse grid',start,'/',len(ids),flush=True)
envgrid=envelope.reshape(xx.shape);np.savez_compressed(OUT/'reverse-envelope-grid.npz',xs=xs,ys=ys,lower_z_mm=envgrid,selected_queries=near)
lower=RegularGridInterpolator((ys,xs),envgrid)(front.vertices[:,[1,0]]);assert np.isfinite(lower).all()
weight=np.clip(fd/.85,0,1);weight=weight*weight*(3-2*weight);back=front.vertices.copy();back[:,2]=(1-weight)*(front.vertices[:,2]-.50)+weight*lower
n=len(front.vertices);v=np.vstack([front.vertices,back]);ef=front.edges_sorted;unique,inv,count=np.unique(ef,axis=0,return_inverse=True,return_counts=True);boundary=front.edges[count[inv]==1];side=np.vstack([np.c_[boundary[:,0],boundary[:,1],boundary[:,1]+n],np.c_[boundary[:,0],boundary[:,1]+n,boundary[:,0]+n]]);ff=np.vstack([front.faces,front.faces[:,::-1]+n,side]);mesh=tm.Trimesh(v,ff,process=False);assert np.array_equal(mesh.triangles[:len(front.faces)],front.triangles)
np.savez_compressed(OUT/'body-exact-solid.npz',vertices=v,faces=ff,immutable_front_face_count=len(front.faces));mesh.export(OUT/'FUL-immutable-front-triangle-back.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('Immutable FUL49 front / new carved reverse · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new reverse/edge volume, no wall/toolpath/art approval','inputs':[{'path':str(t.relative_to(ROOT)),'sha256':hashlib.sha256(t.read_bytes()).hexdigest()} for t in [p,cp,c]],'construction':'Exact dense finalFUL49front retained bitwise includingfrontseam. Lower envelope at .12mm querygrid uses analytic continuous triangle plane/edge extrema of Z−sqrt(.9²−dXY²), original unchanged interiorplanes plus dense finalmargin triangles overlapped. Envelope linearly interpolated onto reverse; free margin verticalsection.50mm transitions to envelopeover.85mm. SourceXYsame. No global minimum claim: interpolation/taper/acceleratorcoverage must be audited. No extra mechanical band, new topbead or altered visiblefront. Reverse/side are new visible geometry and need artreview.','reverse_grid_step_mm':step,'envelope_radius_trial_mm':radius,'reduced_triangle_count':len(tri),'actual_front_triangles_unchanged':True,'topology_closed':bool(mesh.is_watertight),'is_volume':bool(mesh.is_volume),'zero_area':int((mesh.area_faces==0).sum()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
