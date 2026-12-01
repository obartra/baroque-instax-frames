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
OUT=ROOT/f"build/botanical-M1-A-folded-v1{'-solid' if SOLID else '-surface'}-2026-11-23";OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-M1-rear-acanthus-2026-11-23/frozen-M1-whole-visible-body-proposals.json';raw=P.read_bytes();data=json.loads(raw);body=next(x for x in data['units'] if x['id']=='M1-A');flow=next(x for x in body['paths'] if x['id']=='A-P1');p=np.asarray(flow['path_px'],float);factor=.0944206008583691;xy=np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1]
zz=[4.6,4.9,5.3,5.9,6.6,7.3,7.7,7.4,6.7,6.3]
L=[.45,.55,.70,.90,1.20,1.40,1.40,1.0,.65,.32];R=[.50,.70,1.20,1.60,1.50,1.20,1.0,.80,.50,.22]
leftZ=[0,.05,.10,.35,.50,.35,.10,-.15,-.20,-.10];rightZ=[.05,.10,.30,.50,.40,.10,-.25,-.35,-.10,.05]
t=np.linspace(0,1,210);s=np.linspace(-1,1,91);c=CubicSpline(k,np.c_[xy,zz],axis=0,bc_type='natural');center=c(t);tangent=c(t,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
side=np.cross(tangent,[0,0,1.]);side/=np.linalg.norm(side,axis=1,keepdims=True);up=np.cross(side,tangent)
# Independent whole-blade section twists, not a repeated edge bead recipe.
twist=np.deg2rad(PchipInterpolator(k,[0,0,5,12,17,8,-8,-18,-10,0])(t));side0=side.copy();up0=up.copy();side=side0*np.cos(twist[:,None])+up0*np.sin(twist[:,None]);up=-side0*np.sin(twist[:,None])+up0*np.cos(twist[:,None])
a=s[None,:];cross=np.where(a<0,-PchipInterpolator(k,L)(t)[:,None]*abs(a),PchipInterpolator(k,R)(t)[:,None]*a)
height=PchipInterpolator(k,leftZ)(t)[:,None]*np.maximum(-a,0)**1.5+PchipInterpolator(k,rightZ)(t)[:,None]*np.maximum(a,0)**1.5
height+=.12*np.exp(-(a/.23)**2)*np.sin(np.pi*t[:,None])**.8
points=center[:,None,:]+side[:,None,:]*cross[:,:,None]+up[:,None,:]*height[:,:,None]
n,m=points.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c0,d=[q.ravel() for q in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c0],np.c_[a,c0,d]]);surface=tm.Trimesh(points.reshape(-1,3),ff,process=False)
if np.median(surface.face_normals[:,2])<0:surface.invert()
np.savez_compressed(OUT/'authored-middle.npz',vertices=surface.vertices,faces=surface.faces)
notes={'status':'OPEN zero-thickness two-sided artist preview'}
if SOLID:
 from thicken_carved_surface import distance_skin
 from remove_false_bottom_rails import manifold,native
 mesh,notes=distance_skin(surface,.64,pitch=.055,surface_step=.045);np.savez_compressed(OUT/'raw-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/'final-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'M1-A-folded.stl');display=mesh
else:
 mesh=surface;surface.export(OUT/'M1-A-open-middle.ply');display=tm.Trimesh(surface.vertices,np.vstack([surface.faces,surface.faces[:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('M1-A · actual folded leaf surface, no silhouette extrusion · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED folded lamina artist study','source_sha256':hashlib.sha256(raw).hexdigest(),'source_flow_px':p.tolist(),'authored_z_mm':zz,'left_half_width_mm':L,'right_half_width_mm':R,'left_edge_section_mm':leftZ,'right_edge_section_mm':rightZ,'author_hidden_cross_sections_not_source_measured':True,'projection_review_pending':True,'closure':notes,'printed':False},indent=2)+'\n')
