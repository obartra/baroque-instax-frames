"""Continuous shell body and an actual returning lip, unapproved study."""
from pathlib import Path
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,RBFInterpolator,CubicHermiteSpline
from scipy.spatial import Delaunay,cKDTree
import triangle
from paths import ROOT
from volumetric_carving_primitives import rounded_lamina_surface
from critic_mesh_renderer import render
from render_utils import plt
VERSION='v7'
GROUP='S02'
OUT=ROOT/'build/botanical-S02-whole-fan-r1-2026-11-23';OUT.mkdir(exist_ok=True)
INPUT=ROOT/'quality/body-unit-contract-v2/S02-incremental-contract.json';raw=INPUT.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
fan=next(f for f in data['units'] if f['id']==GROUP+'-FAN');lip=next(f for f in data['units'] if f['id']==GROUP+'-LIP')
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
def line(p,n):
 p=np.asarray(p,float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];return CubicSpline(k/k[-1],p,bc_type='natural')(np.linspace(0,1,n))
inner_line=lip['observed_inner_roll_line_px']
if GROUP=='S01' and int(VERSION[1:])>=8:
 # The inner locator is a fold indication, not a free contour. Author its
 # centre return as a broad continuous tongue; retain the exact outer edge.
 inner_line=inner_line[:6]+[[642,130],[649,134],[656,135],[663,130]]+inner_line[9:]
N=360;s=np.linspace(0,1,N);P=line(world(lip['observed_outer_margin_px']),N);Q0=line(world(inner_line),N)
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
window=smooth(s/.07)*smooth((1-s)/.07);Q=P+window[:,None]*(Q0-P)
throat_controls=world(fan['proposed_throat_boundary_px']);throat_controls[0]=P[-1];throat_controls[-1]=P[0]
throat=line(throat_controls,650);boundary=np.vstack([Q,throat[1:-1]]);poly=shapely.Polygon(boundary)
assert poly.is_valid,shapely.is_valid_reason(poly)
xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.08),np.arange(poly.bounds[1],poly.bounds[3],.08));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,*grid.T)];xy=np.vstack([boundary,grid]);segments=np.c_[np.arange(len(boundary)),np.roll(np.arange(len(boundary)),-1)]
tri=triangle.triangulate({'vertices':xy,'segments':segments},'pYqa0.004');assert np.array_equal(tri['vertices'][:len(xy)],xy)
xy=tri['vertices'];faces=tri['triangles']
anchors_px=np.array([[648,244],[624,232],[590,220],[566,205],[590,187],[616,182],[640,192],[668,189],[697,175],[707,190],[681,216],[666,237],[651,250],[550,213],[558,228],[575,236],[596,238],[616,236],[635,240],[664,250],[676,245]])
anchors_z=np.array([3.85,3.75,3.90,4.45,4.55,4.80,4.55,4.70,5.20,4.85,4.25,3.85,3.60,4.30,3.95,3.75,3.65,3.65,3.65,3.60,3.65])
if GROUP=='S02':
 anchors_px=np.array([[640,1036],[620,1027],[590,1022],[550,1014],[560,998],[580,989],[606,981],[638,976],[668,978],[696,978],[704,990],[677,1008],[660,1023],[646,1040],[532,1005],[545,1023],[567,1029],[592,1028],[615,1029],[639,1038],[653,1040]])
 anchors_z=np.array([3.75,3.70,3.80,4.20,4.30,4.65,4.55,4.60,4.55,4.85,4.70,4.20,3.85,3.60,4.35,3.95,3.75,3.65,3.65,3.65,3.60])
outer_px=np.asarray(lip['observed_outer_margin_px']);outer_z=5.3+1.65*np.exp(-((outer_px[:,0]-627)/57)**2)+1.25*np.exp(-((outer_px[:,0]-697)/33)**2)
if VERSION not in ['v2','v3']:outer_z=5.05+.70*np.exp(-((outer_px[:,0]-627)/62)**2)+.58*np.exp(-((outer_px[:,0]-697)/38)**2)
if GROUP=='S02':outer_z=4.95+.65*np.exp(-((outer_px[:,0]-610)/59)**2)+.55*np.exp(-((outer_px[:,0]-687)/38)**2)
inner=world(inner_line);inner_z=np.interp(np.linspace(0,1,len(inner)),np.linspace(0,1,len(outer_z)),outer_z)-(.60 if VERSION in ['v2','v3'] else .25)
control_xy=np.vstack([world(lip['observed_outer_margin_px']),inner,world(anchors_px)]);control_z=np.r_[outer_z,inner_z,anchors_z];field=RBFInterpolator(control_xy,control_z,kernel='thin_plate_spline',smoothing=.005 if VERSION in ['v2','v3'] else .08)
def body_z(points):
 z=field(points)
 for j,path in enumerate(fan['radial_fold_paths_px']):
  path=world(path);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];c=CubicSpline(k,path,bc_type='natural');u=np.linspace(0,k[-1],700);sample=c(u);_,ids=cKDTree(sample).query(points);tt=u[ids]
  for _ in range(6):
   delta=c(tt)-points;d1=c(tt,1);d2=c(tt,2);den=np.sum(d1*d1+delta*d2,axis=1);tt=np.clip(tt-np.clip(np.sum(delta*d1,axis=1)/np.where(np.abs(den)>1e-9,den,1e-9),-.05,.05),0,k[-1])
  distance=np.linalg.norm(points-c(tt),axis=1);f=tt/k[-1];z-=(.12+.035*(j%3))*np.exp(-(distance/(.23+.025*j))**2)*np.sin(np.pi*f)**.8
  if VERSION not in ['v2','v3','v4','v5','v6']:
   tangent=c(tt,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);n=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((points-c(tt))*n,axis=1)
   taper=np.sin(np.pi*f)**1.15
   # Broad unequal concave fields and their turning shoulders, not engraved
   # linework over a planar fan. These are explicit new master poses.
   width=[.66,.85,.72,.92,.78,.62][j];depth=[.26,.38,.31,.42,.34,.25][j]
   z-=depth*np.exp(-(cross/width)**2)*taper
   z+=.17*np.exp(-((cross-width*.95)/(width*.70))**2)*taper

 return z
base=body_z(xy);base_q=base[:N];delta=P-Q
v=np.unique(np.r_[np.linspace(0,1,41),.68]);r=PchipInterpolator([0,.30,.68,1],[0,.55,1,.79])(v)
lip_xy=Q[:,None,:]+delta[:,None,:]*r[None,:,None]
crest=5.3+1.65*np.exp(-(((P[:,0]/.0944206008583691+627)-627)/57)**2)+1.25*np.exp(-(((P[:,0]/.0944206008583691+627)-697)/33)**2)
if VERSION not in ['v2','v3']:crest=5.05+.70*np.exp(-((P[:,0]/.0944206008583691)/62)**2)+.58*np.exp(-((P[:,0]/.0944206008583691+627-697)/38)**2)
if GROUP=='S02':crest=4.95+.65*np.exp(-((P[:,0]/.0944206008583691+627-610)/59)**2)+.55*np.exp(-((P[:,0]/.0944206008583691+627-687)/38)**2)
peak=base_q+window*(crest+.35-base_q);end=base_q+window*(crest-.22-base_q)
eps=1e-4;start_slope=(body_z(Q+eps*delta)-body_z(Q))/eps*PchipInterpolator([0,.30,.68,1],[0,.55,1,.79]).derivative()(0)
if VERSION=='v2':lip_z=CubicHermiteSpline([0,.68,1],np.array([base_q,peak,end]),np.array([start_slope,np.zeros(N),-.65*window]),axis=0)(v).T
else:
 # Spatial return: the crest precedes maximum outward reach. At maximum XY
 # reach Z keeps turning down; both derivatives must not vanish at one cusp.
 outside=base_q+window*(crest+.10-base_q)
 lip_z=CubicHermiteSpline([0,.45,.68,1],np.array([base_q,peak,outside,end]),np.array([start_slope,np.zeros(N),-1.05*window,-.65*window]),axis=0)(v).T
# Closed chart at each end of returned lip: explicitly collapse singular
# endpoint fibers by index at construction, not by deleting tiny faces later.
vv=[list(q)for q in np.c_[xy,base]];rows=np.empty((N,len(v)),int);rows[:,0]=np.arange(N)
for j in range(N):
 if j in [0,N-1]:rows[j,:]=j
 else:
  for k in range(1,len(v)):
   rows[j,k]=len(vv);vv.append([lip_xy[j,k,0],lip_xy[j,k,1],lip_z[j,k]])
ff=list(faces);singular_construction_fibers=0
for j in range(N-1):
 for k in range(len(v)-1):
  a,b,c,d=rows[j,k],rows[j+1,k],rows[j+1,k+1],rows[j,k+1]
  for tri0 in [[a,b,c],[a,c,d]]:
   if len(set(tri0))==3:ff.append(tri0)
   else:singular_construction_fibers+=1
vertices=np.array(vv);surface=tm.Trimesh(vertices,np.array(ff),process=False)
assert (surface.area_faces>0).all(), 'Source loft must be explicit and nondegenerate, no filtering'
np.savez_compressed(OUT/'whole-authored-middle-exact.npz',vertices=surface.vertices,faces=surface.faces)
surface.export(OUT/'mid-surface-diagnostic.ply')
(OUT/'body-domain-diagnostic.json').write_text(json.dumps({'valid':bool(poly.is_valid),'reason':shapely.is_valid_reason(poly),'body_poly_wkt':poly.wkt,'body_boundary_points':len(boundary),'surface_vertices':len(surface.vertices),'surface_faces':len(surface.faces)},indent=2)+'\n')
# This first rolled surface uses a thin artist-master skin. No process limit
# or absence of self-intersection is inferred from is_volume.
# Explicit membrane construction, all sampled boundaries retained. No source
# height, filtering, image noise or independent positive-cavity normal fix.
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
maxstep=.035;sv,sf=tm.remesh.subdivide_to_size(surface.vertices,surface.faces,max_edge=maxstep,max_iter=12);sampled=tm.Trimesh(sv,sf,process=False);assert sampled.edges_unique_length.max()<=maxstep*1.000001
np.savez_compressed(OUT/'sampling-triangles-exact.npz',vertices=sv,faces=sf)
points=sv;tree=cKDTree(points);thickness=.40;pitch=.035;lo=points.min(0)-thickness;hi=points.max(0)+thickness;axes=[np.arange(a,b+pitch,pitch)for a,b in zip(lo,hi)];field=np.empty(tuple(map(len,axes)),dtype='f4');yz=np.stack(np.meshgrid(axes[1],axes[2],indexing='ij'),-1).reshape(-1,2)
for i,x in enumerate(axes[0]):
 xyz=np.c_[np.full(len(yz),x),yz];field[i]=tree.query(xyz,workers=4)[0].reshape(len(axes[1]),len(axes[2]))-thickness/2
rawfield=field.copy();guard=1e-5;near=abs(field)<guard;field[near]=np.where(field[near]<0,-guard,guard);assert np.array_equal(rawfield<0,field<0)
ve,fa,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);ve=ve.astype('f8')+lo;mesh=tm.Trimesh(ve,fa,process=False)
if mesh.volume<0:mesh.invert()
np.savez_compressed(OUT/'fan-exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);np.savez_compressed(OUT/'raw-field.npz',field=rawfield,origin=lo,pitch=pitch,guard=guard)
closure_notes={'construction':'Explicit union of constant-radius.20mm neighborhoods sampled on own complete authored3Dfan/lip middle; not exact nearesttriangle distance or recoveredhiddenreverse. AllMCboundaries retained, globalwindingonly. No face/component/cavity deletion orfill.','middle_singular_endpoint_fibers_explicitly_indexed':int(singular_construction_fibers),'max_sample_triangle_edge_mm':float(sampled.edges_unique_length.max()),'original_and_subdivided_area_mm2':[float(surface.area),float(sampled.area)],'sample_count':len(sv),'pitch_mm':pitch,'guard_mm':guard,'guarded_samples':int(near.sum()),'epsilon_not_wall_or_geometric_motion_bound':True,'nominal_skin_mm':thickness,'skin_not_calibrated':True}
path=OUT/f'{GROUP}-continuous-rolled-fan.stl';mesh.export(path)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low true side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=light,relief_shadows=False);ax.set_title(label)
fig.suptitle(GROUP+' complete continuous fan and returning lip · proposed master · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED isolated continuous fan/lip; side scrolls/root not installed','source_contract_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'closure_notes':closure_notes,'proposed_inner_fold_line_px':inner_line,'source_z_unknown':True,'skin_mm':.40,'skin_calibrated':False,'author_controls_xy_mm':control_xy.tolist(),'author_controls_z_mm':control_z.tolist(),'actual_return_controls':{'max_outer_at_v':.68,'edge_returns_to_fraction':.79,'peak_z_mm':peak.tolist(),'edge_z_mm':end.tolist()},'printed':False},indent=2)+'\n');print(path,flush=True)

(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
