"""Author FUL broad face through its internal crest and lower turned side.

Source supplies projected landmarks/relative face roles, NOT numerical depth.
The new whole section replaces the radial-bowl pose in this broad petal; it
does not add a local rim bump, crop the dark turned lobe or alter the other curl.
"""
import json,hashlib,ast
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-whole-face-v26-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-principal-turns-v21-2026-11-23/flower-1-authored-middle.npz';d=np.load(p);v=d['vertices'].copy().reshape(420,110,3);ff=d['faces'];f=.0944206008583691
ns={}
for node in ast.parse((ROOT/'source/sculpt_botanical_petals.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='FLOWERS' for a in node.targets):exec(compile(ast.Module(body=[node],type_ignores=[]),'<literal>','exec'),{'np':np},ns)
seam=ns['FLOWERS'][0]['seams'][0];theta,t=np.meshgrid(np.linspace(seam,seam+2*np.pi,420,endpoint=False),np.linspace(0,1,110),indexing='ij')
crest_px=np.array([[242,334],[266,328],[277,324],[283,324],[296,340]],float)
curve_xy=np.c_[(crest_px[:,0]-627)*f,(628-crest_px[:,1])*f];knots=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve_xy,axis=0),axis=1))];knots/=knots[-1]
curve=CubicSpline(knots,curve_xy,bc_type='natural');sample=np.linspace(0,1,2500);xy=v[:,:,:2].reshape(-1,2);_,ix=cKDTree(curve(sample)).query(xy);s=sample[ix]
for _ in range(12):
 delta=curve(s)-xy;first=curve(s,1);second=curve(s,2);den=np.sum(first*first+delta*second,axis=1);step=np.sum(delta*first,axis=1)/np.where(abs(den)>1e-10,den,1e-10);s=np.clip(s-np.clip(step,-.012,.012),0,1)
tangent=curve(s,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-curve(s))*normal,axis=1)
crest_z=PchipInterpolator(knots,[6.4,6.8,7.1,7.0,6.5])(s)
inside=np.maximum(cross,0);outside=np.maximum(-cross,0)
target=crest_z-2.4*inside**2/(2.6**2+inside**2)-1.4*outside**2/(1.7**2+outside**2)
from scipy.ndimage import gaussian_filter
target=gaussian_filter(target.reshape(t.shape),(1.2,1.2),mode=['wrap','nearest']).ravel()
def smooth(q):q=np.clip(q,0,1);return q*q*(3-2*q)
angle=np.arctan2(np.sin(theta-.62),np.cos(theta-.62));blend=smooth((.90-abs(angle))/.30)*smooth(t/.40)
v[:,:,2]+=blend*(target.reshape(t.shape)-v[:,:,2]);mesh=tm.Trimesh(v.reshape(-1,3),ff,process=False);np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUL-open-middle.ply')
display=tm.Trimesh(mesh.vertices,np.vstack([ff,ff[:,::-1]]),process=False);cap=tm.load(ROOT/'build/botanical-carved-centres-v4-2026-11-23/flower-1-seedhead.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V26 broad crown into turned outside face · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN unapproved artistic proposal','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_landmark_note':'Independent source-only crown proposal. Numerical Z/sections authored. Endpoint296,340 and lower dark lobe278,349 lie outside current exact middle triangles; no invented exact ray interpolation or approved contour claimed. Source silhouette remains inherited proposal.','crest_px':crest_px.tolist(),'crest_z_mm':[6.4,6.8,7.1,7,6.5],'whole_section':'Unequal saturating inside 2.4mm/2.6mm scale and outside 1.4mm/1.7mm scale around curved internal crest. Target fairing1.2 angular/radial samples removes closest-curve switch detail. Angular broad-petal transition with proximal gathering taper; unrelated angle1.74 return unchanged. All new geometry unapproved.','XY_changed':False,'max_delta_mm':float(abs(v.reshape(-1,3)[:,2]-d['vertices'][:,2]).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
