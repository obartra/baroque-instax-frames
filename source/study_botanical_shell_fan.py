"""Source-located intentional shell master study, not a print-ready revision."""
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,RBFInterpolator
from scipy.spatial import Delaunay,cKDTree
from paths import ROOT
from volumetric_carving_primitives import rounded_lamina_surface
from critic_mesh_renderer import render
from render_utils import plt

OUT=ROOT/'build/botanical-shell-fan-study-v1-2026-11-22';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'quality/body-unit-contract-v2/S01-incremental-contract.json';raw=SOURCE.read_bytes();data=json.loads(raw)
(OUT/'source-contract.json').write_bytes(raw)
fan=data['units'][0];lip=data['units'][1];factor=.0944206008583691
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor]
outline=np.array(fan['observed_scallop_margin_px']+fan['proposed_throat_boundary_px'][1:],float)
if np.linalg.norm(outline[-1]-outline[0])>1e-8:outline=np.vstack([outline,outline[0]])
xy=world(outline);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];boundary=CubicSpline(d,xy,bc_type='periodic')(np.linspace(0,d[-1],1100,endpoint=False));poly=shapely.Polygon(boundary)
xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.07),np.arange(poly.bounds[1],poly.bounds[3],.07));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,*grid.T)];points=np.vstack([boundary,grid]);ff=Delaunay(points).simplices;cent=points[ff].mean(axis=1);ff=ff[shapely.contains_xy(poly.buffer(1e-8),*cent.T)]
# Deliberate artistic section controls: unequal lip height, lower returned
# margin, concave fan field and a localized gathered throat. No tone-to-Z.
outer=world(lip['observed_outer_margin_px']);inner=world(lip['observed_inner_roll_line_px'])
outer_z=np.array([5.35,5.90,6.30,6.75,7.05,7.35,7.15,6.72,6.68,7.55,7.85,7.65,7.30,7.15,6.95,6.55,6.15,5.72])
inner_z=np.interp(np.linspace(0,1,len(inner)),np.linspace(0,1,len(outer)),outer_z)-.50
anchors_px=np.array([[648,244],[624,232],[590,220],[566,205],[590,187],[616,182],[640,192],[668,189],[697,175],[707,190],[681,216],[666,237],[651,250],[550,213],[558,228],[575,236],[596,238],[616,236],[635,240],[664,250],[676,245]])
anchors_z=np.array([3.85,3.75,3.90,4.45,4.55,4.80,4.55,4.70,5.20,4.85,4.25,3.85,3.60,4.30,3.95,3.75,3.65,3.65,3.65,3.60,3.65])
control_xy=np.vstack([outer,inner,world(anchors_px)]);control_z=np.r_[outer_z,inner_z,anchors_z]
z=RBFInterpolator(control_xy,control_z,kernel='thin_plate_spline',smoothing=.005)(points)
root=world([[648,244]])[0];radius=np.linalg.norm(points-root,axis=1)
for j,line in enumerate(fan['radial_fold_paths_px']):
 line=world(line);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];curve=CubicSpline(k,line,bc_type='natural');sample=curve(np.linspace(0,k[-1],700));dist,ids=cKDTree(sample).query(points)
 # Each channel gathers into the throat and ends before the returned lip.
 f=ids/(len(sample)-1);weight=np.sin(np.pi*f)**.8
 z-=(.12+.035*(j%3))*np.exp(-(dist/(.23+.025*j))**2)*weight
skin=.48+.35*np.exp(-(radius/2.4)**2)
mesh=rounded_lamina_surface(np.c_[points,z],ff,skin);path=OUT/'S01-fan-master.stl';mesh.export(path)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low true side',5,-90,None)]):
 buf=render(ax,[(mesh,np.array([.60]*3))],e,a,width=1000,light_direction=light,return_buffers=True,relief_shadows=False);ax.set_title(label);lo,hi=buf['lo'],buf['hi'];x,y=lo+.06*(hi-lo);ax.plot([x,x+2],[y,y],c='#222',lw=2);ax.text(x+1,y+.2,'2 mm',ha='center',fontsize=8)
fig.suptitle('S01 continuous shell fan · authored 3D sections · isolated unapproved sculpture study');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
rec={'status':'UNAPPROVED ISOLATED SCULPTURE STUDY; side scrolls/throat not installed','source_contract_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'authored_control_xy_mm':control_xy.tolist(),'authored_control_z_mm':control_z.tolist(),'source_z_unknown':True,'physical_skin_uncalibrated':True,'normal_thickness_range_mm':[float(skin.min()),float(skin.max())],'bbox_mm':mesh.bounds.tolist(),'volume_mm3':mesh.volume,'printed':False,'published':False}
(OUT/'study.json').write_text(json.dumps(rec,indent=2)+'\n');print(path,flush=True)
