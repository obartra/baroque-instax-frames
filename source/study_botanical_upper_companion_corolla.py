"""Continuous upper companion bloom: no cropped visible-face petal panels."""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import PchipInterpolator,CubicSpline
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v9'
SURFACE_ONLY='--surface-only' in sys.argv
OUT=ROOT/f"build/botanical-upper-companion-corolla-{VERSION}{'-surface-only' if SURFACE_ONLY else ''}-2026-11-23";OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json';raw=P.read_bytes();source=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
center_px=np.array([283.,170.]);factor=.0944206008583691;center=np.array([(283-627)*factor,(628-170)*factor]);parts=[]
organ=next(u for u in source['organs'] if u['id']=='FUT')
# The whole visible-organ proposal is independent of face-contact masks. Its
# lower-left closure is explicitly occluded by FUL, not a new exposed petal tip.
edge=np.array(organ['proposed_closed_visible_body_study_projection_px'],float);domain=shapely.Polygon(edge);assert domain.is_valid
d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];trace=CubicSpline(d,edge,bc_type='periodic')(np.linspace(0,d[-1],5000,endpoint=False));angles=np.unwrap(np.arctan2(trace[:,1]-170,trace[:,0]-283));
if angles[-1]<angles[0]:trace=trace[::-1];angles=np.unwrap(np.arctan2(trace[:,1]-170,trace[:,0]-283))
steps=np.abs(np.diff(np.r_[angles,angles[0]+2*np.pi]));u=angles[0]+2*np.pi*np.r_[0,np.cumsum(steps[:-1])]/sum(steps)
seams=np.array([-.30,.90,2.25,3.55,4.95,2*np.pi-.30]);theta,t=np.meshgrid(np.linspace(seams[0],seams[-1],420,endpoint=False),np.linspace(0,1,110),indexing='ij');knots=np.array([0,.22,.52,.80,.94,1.])
# Five independently posed cup sectors; lower-left gathered face is concealed
# by the foreground bloom in source, not claimed as observed petal anatomy.
Z=[[4.4,4.2,4.6,5.45,6.1,5.8],[4.45,4.15,4.5,5.7,6.5,6.1],[4.5,4.2,4.8,6.15,6.95,6.55],[4.45,4.1,4.65,5.9,6.6,6.15],[4.4,4.15,4.6,5.65,6.35,6.05]]
L=[[0,.1,.2,.4,.35,.1],[0,-.1,.1,.3,.45,.15],[0,.1,.4,.6,.25,.05],[0,-.1,.2,.4,.35,.1],[0,.1,.3,.5,.4,.1]]
R=[[0,-.1,.15,.3,.4,.1],[0,.1,.3,.5,.3,.1],[0,-.1,.1,.2,.45,.2],[0,.1,.4,.6,.35,.1],[0,-.1,.1,.3,.25,.05]]
weights=[];height=[]
for j in range(5):
 mid=(seams[j]+seams[j+1])/2;half=(seams[j+1]-seams[j])/2;delta=np.arctan2(np.sin(theta-mid),np.cos(theta-mid));local=np.clip(delta/half,-1,1);w=np.clip((half+.18-abs(delta))/.36,0,1);w=w*w*(3-2*w);weights.append(w);height.append(PchipInterpolator(knots,Z[j])(t)+PchipInterpolator(knots,L[j])(t)*np.maximum(-local,0)**1.5+PchipInterpolator(knots,R[j])(t)*np.maximum(local,0)**1.5)
weights=np.array(weights);weights/=weights.sum(axis=0);z=np.sum(weights*np.array(height),axis=0)
x=np.interp(theta,np.r_[u-2*np.pi,u,u+2*np.pi],np.tile((trace[:,0]-283)*factor,3));y=np.interp(theta,np.r_[u-2*np.pi,u,u+2*np.pi],np.tile((trace[:,1]-170)*factor,3));radius=np.hypot(x,y);da=np.arctan2(np.sin(np.arctan2(y,x)-theta),np.cos(np.arctan2(y,x)-theta));radial=PchipInterpolator(knots,[0,.22,.58,.91,1,.984])(t);r=1.35+(radius-.18-1.35)*radial;direction=theta+da*radial
# Source lower-right return: retain the complete outer shoulder near the traced
# margin while the actual terminal edge turns inward/up over its own petal.
# The source internal curl remains inside this organ, not an exterior notch.
roll_delta=np.arctan2(np.sin(direction-.96),np.cos(direction-.96));roll_weight=np.exp(-(roll_delta/.31)**4)
roll_t=np.array([0,.63,.78,.87,.94,1.]);rolled_fraction=PchipInterpolator(roll_t,[0,.69,.97,1.,.965,.86])(t);rolled_r=1.35+(radius-.18-1.35)*rolled_fraction
r=r*(1-roll_weight)+rolled_r*roll_weight
z+=roll_weight*PchipInterpolator(roll_t,[0,0,.08,.38,.93,1.08])(t)
for j,seam in enumerate(seams[:-1]):
 curve=seam+(.09 if j%2 else -.07)*np.sin(np.pi*t);delta=np.arctan2(np.sin(theta-curve),np.cos(theta-curve))*r;z-=(.10+.02*(j%3))*np.exp(-(delta/.65)**2)*np.sin(np.pi*t)**2
lip=np.clip((t-.70)/.30,0,1);z+=.32*np.sin(np.pi*lip)**1.5;points=np.stack([center[0]+r*np.cos(direction),center[1]-r*np.sin(direction),z],axis=2)
# Whole forward petal: an authored curved transverse face continues from its
# proximal gathering to the free edge. There is no bounded overlay strip.
from scipy.spatial import cKDTree
fold_px=np.array([[267,187],[286,193],[305,199],[321,207],[329,217]],float)
fold_world=np.c_[(fold_px[:,0]-627)*factor,(628-fold_px[:,1])*factor]
fk=np.r_[0,np.cumsum(np.linalg.norm(np.diff(fold_world,axis=0),axis=1))];fk/=fk[-1]
fold=CubicSpline(fk,fold_world,bc_type='natural');samples=np.linspace(0,1,1600);xy=points[:,:,:2].reshape(-1,2);_,ix=cKDTree(fold(samples)).query(xy);s=samples[ix]
for _ in range(10):
 delta=fold(s)-xy;first=fold(s,1);second=fold(s,2);denom=np.sum(first*first+delta*second,axis=1);step=np.sum(delta*first,axis=1)/np.where(abs(denom)>1e-10,denom,1e-10);s=np.clip(s-np.clip(step,-.02,.02),0,1)
tangent=fold(s,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-fold(s))*normal,axis=1)
longitudinal=PchipInterpolator(fk,[5.60,5.80,6.20,6.40,6.50])(s)
front=np.maximum(-cross,0);rear=np.maximum(cross,0)
face=longitudinal-1.5*front**2/(2.0**2+front**2)-2.0*rear**2/(2.0**2+rear**2)
def smooth(q):q=np.clip(q,0,1);return q*q*(3-2*q)
blend=smooth((np.sin(direction)+.10)/.55)*smooth(t/.18)
# Preserve the authored lifted distal return in this continuous face.
returned_lift=roll_weight*PchipInterpolator(roll_t,[0,0,.08,.38,.93,1.08])(t)
target=face.reshape(t.shape)+returned_lift
points[:,:,2]+=blend*(target-points[:,:,2])
# Independently offset skins crossed in V3. Form a real solid neighborhood of
# the authored curved membrane, preserving its roll without hidden sheet skins.
from thicken_carved_surface import distance_skin
n,k,_=points.shape;ids=np.arange(n*k).reshape(n,k);nextids=np.roll(ids,-1,axis=0);a=ids[:,:-1].ravel();b=nextids[:,:-1].ravel();c=nextids[:,1:].ravel();d=ids[:,1:].ravel();surface=tm.Trimesh(points.reshape(-1,3),np.vstack([np.c_[a,b,c],np.c_[a,c,d]]),process=False);np.savez_compressed(OUT/'authored-middle-surface.npz',vertices=surface.vertices,faces=surface.faces)
if SURFACE_ONLY:
 mesh=surface;closure_notes={'status':'OPEN authored middle surface only; no closed solid or manufacturing claims'};mesh.export(OUT/'FUT-open-middle.ply')
else:
 mesh,closure_notes=distance_skin(surface,.58,pitch=.06,surface_step=.05);np.savez_compressed(OUT/'exact-closed-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUT-continuous-corolla.stl')
display=tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False) if SURFACE_ONLY else mesh
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(display,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('FUT whole visible-organ corolla proposal · hidden contact with FUL inferred · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED continuous whole-corolla anatomy proposal','source_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256((OUT/('FUT-open-middle.ply' if SURFACE_ONLY else 'FUT-continuous-corolla.stl')).read_bytes()).hexdigest(),'outline':'Independent whole visible-organ source proposal, including explicitly inferred FUL occlusion connector; no face-polygon union','hidden_lower_left_petal_identity_uncertain':True,'authored_pose_z':Z,'authored_pose_left':L,'authored_pose_right':R,'lower_right_return':{'angle_radians':.96,'angular_width':.31,'longitudinal_stations':roll_t.tolist(),'radial_fraction':[0,.69,.97,1.,.965,.86],'height_delta_mm':[0,0,.08,.38,.93,1.08]},'closure':closure_notes,'forward_primary_face':{'construction':'Base longitudinal pose rises as a whole broad convex forward petal, then falls into its outer returned margin; no localized overlaid face, Gaussian shoulder or new transverse shelf','front_construction':'Whole source-curved transverse field, saturating unequal face depths, broad hemisphere transition and proximal gathering taper; no radial end-window or bounded XY strip','transverse_crest_px':fold_px.tolist(),'crest_z_mm':[5.6,5.8,6.2,6.4,6.5],'same_sectors_and_complete_source_outline':True},'printed':False},indent=2)+'\n')
