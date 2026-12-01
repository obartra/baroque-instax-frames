"""BLR primary solid: a source-shaped, convex wrapped body with ordered folds.

Unlike the rejected stacked-face studies this is a whole closed volume. XY
follows the independent visible-body proposal; transverse depth, back and fold
sections are artist-authored hypotheses, not source brightness or hidden fact.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from volumetric_carving_primitives import swept_branch
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-full-wrapped-body-v1-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
organ=next(o for o in data['organs'] if o['id']=='BLR');edge=np.array(organ['proposed_closed_visible_body_study_projection_px'],float);dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];curve=CubicSpline(dist,edge,bc_type='periodic');poly=shapely.Polygon(curve(np.linspace(0,dist[-1],3000,endpoint=False)));assert poly.is_valid
factor=.0944206008583691
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor]
N=380;K=420;ys=np.linspace(poly.bounds[1]+.025,poly.bounds[3]-.025,N);center=[];rx=[]
for y in ys:
 section=poly.intersection(shapely.LineString([[900,y],[1120,y]]));assert section.geom_type=='LineString',(y,section.geom_type);xx=np.array(section.coords)[:,0];center.append((xx.min()+xx.max())/2);rx.append((xx.max()-xx.min())/2*factor)
center=np.array(center);rx=np.array(rx);u=(ys-ys.min())/(ys.max()-ys.min());cz=PchipInterpolator([0,.25,.55,.80,1],[4.05,3.75,3.65,3.55,3.35])(u);rz=PchipInterpolator([0,.18,.43,.66,.88,1],[.20,1.80,2.65,2.45,1.20,.18])(u)
phi=np.linspace(0,2*np.pi,K,endpoint=False);px=center[:,None]+rx[:,None]/factor*np.cos(phi)[None,:];py=np.broadcast_to(ys[:,None],px.shape);xy=world(np.c_[px.ravel(),py.ravel()]);z=cz[:,None]+rz[:,None]*np.sin(phi)[None,:];front=np.maximum(np.sin(phi),0)[None,:]
records=[]
for feature in organ['internal_rim_and_contact_paths']:
 ident=feature['id'];path=world(feature['run_px']);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];k/=k[-1];c=CubicSpline(k,path,bc_type='natural');tt=np.linspace(0,1,900);pp=c(tt);_,ids=cKDTree(pp).query(xy);t=tt[ids]
 for _ in range(8):
  delta=c(t)-xy;first=c(t,1);second=c(t,2);h=np.sum(first*first+delta*second,axis=1);s=np.sum(delta*first,axis=1)/np.where(abs(h)>1e-10,h,1e-10);t=np.clip(t-np.clip(s,-.02,.02),0,1)
 tangent=c(t,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-c(t))*normal,axis=1);distance=np.linalg.norm(xy-c(t),axis=1);window=(.35+.65*np.sin(np.pi*t)**.7)*np.exp(-(distance/1.15)**4)
 # Internal overlaps have broad convex shoulders and offset concave scoops;
 # the major front roll is stronger than the subordinate seam/outer rear line.
 amplitude=.43 if ident in ['BLR-FRONT-UPPER-LIP','BLR-LEFT-FRONT-LIP'] else .28
 deformation=(amplitude*np.exp(-((cross-.18)/.38)**2)-amplitude*.80*np.exp(-((cross+.25)/.28)**2))*window
 z+=deformation.reshape(N,K)*front**.6;records.append({'id':ident,'author_shoulder_rise_mm':amplitude,'author_scoop_depth_mm':-amplitude*.8,'not_through_cut':True})
# The source shows a small partially visible interior patch, not an aperture
# through the body. Recess it behind the high foreground wraps.
patch=world([[1013,925]])[0];recess=.76*np.exp(-np.sum(((xy-patch)/[1.25,.72])**2,axis=1));z-=recess.reshape(N,K)*front**1.2
v=np.c_[xy,z.ravel()];a=np.arange(N*K).reshape(N,K);b=np.roll(a,-1,axis=1);faces=[np.c_[a[:-1].ravel(),b[:-1].ravel(),b[1:].ravel()],np.c_[a[:-1].ravel(),b[1:].ravel(),a[1:].ravel()]]
v=np.vstack([v,[*world([[center[0],ys[0]]])[0],cz[0]],[*world([[center[-1],ys[-1]]])[0],cz[-1]]]);faces.extend([np.c_[np.full(K,len(v)-2),b[0],a[0]],np.c_[np.full(K,len(v)-1),a[-1],b[-1]]]);mesh=tm.Trimesh(v,np.vstack(faces),process=False);mesh.fix_normals();assert mesh.is_volume;mesh.export(OUT/'BLR-continuous-wrapped-body.stl');parts=[mesh]
# Five small interior grains, posed on the recessed surface, not an exposed dome.
for i,(x,y,r) in enumerate([(1004,924,.20),(1011,923,.21),(1018,925,.22),(1008,929,.18),(1016,930,.18)]):
 p=world([[x,y]])[0];idx=np.argmin(np.linalg.norm(mesh.vertices[:,:2]-p,axis=1)+np.where(mesh.vertices[:,2]<4.,100,0));zz=mesh.vertices[idx,2];grain=tm.creation.icosphere(subdivisions=3,radius=r);grain.apply_scale([1,.8,.8]);grain.apply_translation([*p,zz+.08]);grain.export(OUT/f'BLR-interior-grain-{i+1}.stl');parts.append(grain)
root=world([[984,1013],[1003,1004],[1017,989]]);stem=swept_branch(np.c_[root,[2.25,2.65,3.25]],[.30,.42,.56],[.25,.32,.40],profile='carved');stem.export(OUT/'BLR-root.stl');parts.append(stem);tm.util.concatenate(parts).export(OUT/'BLR-raw-assembly.ply')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BLR continuous wrapped primary-body proposal · authored depth/back · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole closed convex primary body with structural wrap folds, not print-ready','source_sha256':hashlib.sha256(raw).hexdigest(),'body_sha256':hashlib.sha256((OUT/'BLR-continuous-wrapped-body.stl').read_bytes()).hexdigest(),'author_transverse_center_z_mm':[4.05,3.75,3.65,3.55,3.35],'author_transverse_half_depth_mm':[.20,1.80,2.65,2.45,1.20,.18],'sculptural_folds':records,'interior_recess_mm':.76,'opening_is_not_a_through_hole':True,'printed':False,'open_issues':['Primary source/period anatomy and overlap hierarchy independent review required','No claim hidden back is observed','No calibrated skin/support/fit or installed FLR clearance','Small grains still uncalibrated']},indent=2)+'\n')
