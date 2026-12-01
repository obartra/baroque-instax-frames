"""Authored folded ribbon study for the source's upper-left rear acanthus.

The primary source flow ends on an interior returned tip. Its plan-view
silhouette is therefore not a flat parameter domain. This study permits a
genuinely overfolded 3D lamina; source projection is a review target, not a cut.
"""
import json,hashlib,sys
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator,CubicSpline
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
SOLID='--solid' in sys.argv
OUT=ROOT/f"build/botanical-M1-A-folded-v5{'-solid' if SOLID else '-surface'}-2026-11-23";OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-M1-rear-acanthus-2026-11-23/frozen-M1-whole-visible-body-proposals.json';raw=P.read_bytes();data=json.loads(raw);body=next(x for x in data['units'] if x['id']=='M1-A');flow=next(x for x in body['paths'] if x['id']=='A-P1');p=np.asarray(flow['path_px'],float);factor=.0944206008583691;xy=np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1]
# Authored stations follow whole body, not the bright primary crest as an axis.
# Left/right are explicitly unequal observed projected face margins; no tube offset.
center_px=np.array([[144,207],[146,192],[148,178],[157,164],[159,151],[151,141],[139,141],[128,148],[129,156],[132,156]],float)
left_px=np.array([[133,209],[139,192],[136,178],[140,168],[137,158],[132,153],[128,156],[122,159],[125,163],[131,157]],float)
right_px=np.array([[150,207],[151,191],[155,179],[178,163],[189,158],[176,136],[153,129],[131,138],[120,153],[133,155]],float)
zz=[4.6,4.9,5.5,6.1,6.9,7.5,7.7,7.4,6.3,5.9]
leftZ=[0,-.1,.2,-.3,-.5,-.7,-.2,0,.15,0];rightZ=[0,-.1,-.2,-.15,.05,.1,.1,.15,-.1,0]
# Master edge cross-sections account for closure thickness explicitly. This
# retracts the middle lamina's free face margins; no final mesh is silhouette-cut.
# Occluded lower root and flower-contact right margin are left to installed review.
for rail,weight in [(left_px,[0,.95,1,1,1,1,1,1,.8,0]),(right_px,[0,0,0,.2,1,1,1,1,.8,0])]:
 direction=center_px-rail;length=np.linalg.norm(direction,axis=1,keepdims=True)
 rail+=direction/np.maximum(length,1e-8)*np.minimum(length*.45,.28/factor)*np.asarray(weight)[:,None]
k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(center_px,axis=0),axis=1))];k/=k[-1]
t=np.linspace(0,1,240);s=np.linspace(-1,1,101);a=s[None,:]
def interp(px):
 xy=np.c_[(px[:,0]-627)*factor,(628-px[:,1])*factor]
 return CubicSpline(k,xy,axis=0,bc_type='natural')(t)
center=interp(center_px);left=interp(left_px);right=interp(right_px)
xy=center[:,None,:]+np.where((a<0)[:,:,None],(center-left)[:,None,:]*a[:,:,None],(right-center)[:,None,:]*a[:,:,None])
height=PchipInterpolator(k,zz)(t)[:,None]+np.where(a<0,PchipInterpolator(k,leftZ)(t)[:,None]*abs(a)**1.6,PchipInterpolator(k,rightZ)(t)[:,None]*abs(a)**1.6)
depth=PchipInterpolator(k,[.05,.2,.55,.95,1.15,1.0,.60,.20,.08,0])(t)
height-=depth[:,None]*np.sin(np.pi*np.clip(a,0,1))**1.5
height+=.20*np.sin(np.pi*np.clip(-a,0,1))**1.5*np.sin(np.pi*t[:,None])
# broad cross sections own the face, without a constant boundary bead or added vein.
points=np.concatenate([xy,height[:,:,None]],axis=2)
L=left_px.tolist();R=right_px.tolist()
n,m=points.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c0,d=[q.ravel() for q in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c0],np.c_[a,c0,d]]);surface=tm.Trimesh(points.reshape(-1,3),ff,process=False)
if np.median(surface.face_normals[:,2])<0:surface.invert()
np.savez_compressed(OUT/'authored-middle.npz',vertices=surface.vertices,faces=surface.faces)
notes={'status':'OPEN zero-thickness two-sided artist preview'}
if SOLID:
 from thicken_carved_surface import distance_skin
 from remove_false_bottom_rails import manifold,native
 mesh,notes=distance_skin(surface,.64,pitch=.055,surface_step=.045);np.savez_compressed(OUT/'raw-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/'final-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'M1-A-folded.stl');rt=tm.load_mesh(OUT/'M1-A-folded.stl');assert np.array_equal(np.asarray(rt.triangles,dtype=np.float32),np.asarray(mesh.triangles,dtype=np.float32));display=mesh
else:
 mesh=surface;surface.export(OUT/'M1-A-open-middle.ply');display=tm.Trimesh(surface.vertices,np.vstack([surface.faces,surface.faces[:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('M1-A · actual folded leaf surface, no silhouette extrusion · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED folded lamina artist study','source_sha256':hashlib.sha256(raw).hexdigest(),'source_flow_px':p.tolist(),'authored_z_mm':zz,'left_edge_section_mm':leftZ,'right_edge_section_mm':rightZ,'author_hidden_cross_sections_not_source_measured':True,'projection_review_pending':True,'middle_face_margin_retraction_mm':.28,'retraction_scope':'Authored transverse free-face boundaries, not a solid clipping mask; hidden root/contact outside this correction','authored_center_stations_px':center_px.tolist(),'authored_left_stations_px':left_px.tolist(),'authored_right_stations_px':right_px.tolist(),'closure':notes,'printed':False},indent=2)+'\n')
