"""Complete a sculpted petal back without a silhouette plate or new front cap.

Actual lower triangles of individually authored wrapping petals constrain the
front of this new back. The hidden transverse back remains an artist proposal.
No body brightness or pixel heights are sampled.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-wrapped-back-completion-v4-2026-11-23';OUT.mkdir(exist_ok=True)
PARTS=ROOT/'build/botanical-wrapped-companion-v3-2026-11-23';P=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json';raw=P.read_bytes();organ=next(o for o in json.loads(raw)['organs'] if o['id']=='BLR');(OUT/'source-contract.json').write_bytes(raw)
factor=.0944206008583691
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor]
edge=world(organ['proposed_closed_visible_body_study_projection_px']);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];edge=CubicSpline(d,edge,bc_type='periodic')(np.linspace(0,d[-1],1400,endpoint=False));poly=shapely.Polygon(edge).buffer(-.45);assert poly.is_valid and poly.geom_type=='Polygon'
edge=np.array(poly.exterior.coords[:-1])
xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.075),np.arange(poly.bounds[1],poly.bounds[3],.075));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,grid[:,0],grid[:,1])];rings=[]
for inset in [.02,.05,.10,.20,.35,.50]:
 p=poly.buffer(-inset)
 for q in ([p] if p.geom_type=='Polygon' else p.geoms):
  if not q.is_empty:rings.extend([q.exterior.interpolate(t).coords[0] for t in np.linspace(0,q.exterior.length,int(q.exterior.length/.07),endpoint=False)])
xy=np.unique(np.vstack([edge,grid,rings]),axis=0);ff=Delaunay(xy).simplices;ff=ff[shapely.contains_xy(poly.buffer(1e-7),xy[ff].mean(axis=1)[:,0],xy[ff].mean(axis=1)[:,1])]
origins=np.c_[xy,np.full(len(xy),-10.)];directions=np.tile([0,0,1.],(len(xy),1));upper=np.full(len(xy),-np.inf);parts=[];hashes={}
for p in sorted(PARTS.glob('BLR-P*-wrap.stl')):
 mesh=tm.load(p);parts.append(mesh);hits,ids,_=mesh.ray.intersects_location(origins,directions,multiple_hits=True);lower=np.full(len(xy),np.inf);np.minimum.at(lower,ids,hits[:,2]);valid=np.isfinite(lower);upper[valid]=np.maximum(upper[valid],lower[valid]+.15);hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();print(p.name,flush=True)
missing=~np.isfinite(upper)
if missing.any():
 from scipy.spatial import cKDTree
 _,ix=cKDTree(xy[~missing]).query(xy[missing]);upper[missing]=upper[~missing][ix]-.12
# This inner rear body ends .45mm inside the proposed source envelope. It
# joins the petals behind their margins rather than manufacturing a new lip
# around their full silhouette. The source interior patch is a shallow recess,
# not a guessed through-hole or complete round aperture.
patch=world([[1014,925]])[0];q=np.sum(((xy-patch)/[1.40,.85])**2,axis=1);well=np.exp(-q**2);upper=upper*(1-well)+4.35*well
# Explicit convex rear, tapering into actual lower faces within the petals.
center=world([[1018,943]])[0];r=np.linalg.norm((xy-center)/[5.7,5.6],axis=1);back=3.2-1.20*np.maximum(1-r*r,0)**.65;distance=shapely.distance(shapely.points(xy),poly.boundary);depth=np.maximum(upper-back,.06)*(1-np.exp(-distance/.65));lower=upper-np.maximum(depth,.025);middle=(upper+lower)/2;skin=upper-lower;body=rounded_height_lamina(np.c_[xy,middle],ff,skin);body.export(OUT/'BLR-shaped-petal-back.stl');parts.append(body)
for p in sorted(PARTS.glob('BLR-interior-grain-*.stl')):parts.append(tm.load(p));hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['BLR-proposed-calyx.stl','BLR-internal-petal-root-gather.stl','BLR-proposed-local-root.stl']:
 p=PARTS/name;parts.append(tm.load(p));hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
tm.util.concatenate(parts).export(OUT/'BLR-raw-assembly.ply')
# Render the actual solid union as well: concatenated intersecting skins cause
# misleading coincident contact fringes. This does not certify source anatomy.
import manifold3d as md
from remove_false_bottom_rails import manifold,native
solid=md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add);assert solid.status()==md.Error.NoError
union=native(solid);np.savez_compressed(OUT/'BLR-raw-solid.npz',vertices=union.vertices,faces=union.faces)
union=native(solid.simplify(.00001));np.savez_compressed(OUT/'BLR-final-solid.npz',vertices=union.vertices,faces=union.faces)
import io
serialized=union.export(file_type='stl');check=tm.load(io.BytesIO(serialized),file_type='stl',process=False);uv,inv=np.unique(check.vertices,axis=0,return_inverse=True);check=tm.Trimesh(uv,inv[check.faces],process=False)
print('EXACT FLOAT32',check.is_watertight,check.is_volume,int(np.count_nonzero(check.area_faces==0)),flush=True)
assert check.is_volume and not np.count_nonzero(check.area_faces==0)
(OUT/'BLR-union.stl').write_bytes(serialized);parts=[union]
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BLR actual-petal shaped back proposal · no new frontal cap · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED actual-petal back completion experiment','source_sha256':hashlib.sha256(raw).hexdigest(),'petal_inputs_sha256':hashes,'body_sha256':hashlib.sha256((OUT/'BLR-shaped-petal-back.stl').read_bytes()).hexdigest(),'front_constraint':'Actual per-petal lowest ray-triangle intersections + .15mm inferred joining overlap. Existing visible petals unchanged.','rear_proposal':'Convex inner rear body .45mm inside original source envelope, joins behind existing petal margins; shallow authored interior well 4.35mm, no through-hole','nearest_fallback_xy_count':int(missing.sum()),'hidden_rear_not_observed':True,'printed':False,'open_issues':['Source anatomy and new body/front occlusion require review','Actual union/connection not yet certified','Overhang/feature calibration and installed FLR/root pending']},indent=2)+'\n')
