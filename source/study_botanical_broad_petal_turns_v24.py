"""Broader turning face study on V21 whole corollas, not thicker edge beads.

Freeze source-specific XY and unrelated lower FUL return. Change the entire
longitudinal section of a named broad blade, permitting the shoulder to rise
and its broad outer face to fall/flare. No clipping, hidden support apron or
image-height field. OPEN two-sided artist diagnostic only.
"""
import json,hashlib,ast
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-broad-petal-turns-v24-surface-2026-11-23';OUT.mkdir(exist_ok=True)
ns={}
for node in ast.parse((ROOT/'source/sculpt_botanical_petals.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='FLOWERS' for a in node.targets):exec(compile(ast.Module(body=[node],type_ignores=[]),'<literal>','exec'),{'np':np},ns)
records=[]
for i in [1]:
 p=ROOT/f'build/botanical-principal-turns-v21-2026-11-23/flower-{i+1}-authored-middle.npz';raw=p.read_bytes();d=np.load(p);v=d['vertices'].copy().reshape(420,110,3);ff=d['faces'];seams=ns['FLOWERS'][i]['seams'];theta,t=np.meshgrid(np.linspace(seams[0],seams[0]+2*np.pi,420,endpoint=False),np.linspace(0,1,110),indexing='ij')
 angle=.48 if i==0 else 2.50;width=.52 if i==0 else .40;delta=np.arctan2(np.sin(theta-angle),np.cos(theta-angle));w=np.exp(-(delta/width)**4)
 stations=[0,.36,.58,.73,.84,.93,1]
 change=[0,0,.18,.85,.50,-.55,-1.15] if i==0 else [0,0,.14,.65,.45,-.10,-.45]
 dz=w*PchipInterpolator(stations,change)(t)
 # A whole curved transverse face feeds the existing true returned XY lip.
 # No bounded strip or narrow ridge overlay: the full source-located blade
 # hemisphere receives unequal broad inward/outward faces.
 curve_px=np.array([[1032,848],[1038,860],[1044,872],[1054,883],[1065,890]],float)
 curve_xy=np.c_[(curve_px[:,0]-627)*.0944206008583691,(628-curve_px[:,1])*.0944206008583691]
 fk=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve_xy,axis=0),axis=1))];fk/=fk[-1];curve=CubicSpline(fk,curve_xy,axis=0,bc_type='natural');ss=np.linspace(0,1,1600);xy=v[:,:,:2].reshape(-1,2);_,ix=cKDTree(curve(ss)).query(xy);uu=ss[ix]
 for _ in range(10):
  delta_xy=curve(uu)-xy;first=curve(uu,1);second=curve(uu,2);denom=np.sum(first*first+delta_xy*second,axis=1);step=np.sum(delta_xy*first,axis=1)/np.where(abs(denom)>1e-10,denom,1e-10);uu=np.clip(uu-np.clip(step,-.02,.02),0,1)
 tangent=curve(uu,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-curve(uu))*normal,axis=1)
 crest_z=[7.0,7.4,7.3,6.9,6.4];crest=PchipInterpolator(fk,crest_z)(uu);toward_cup=np.maximum(cross,0);outer=np.maximum(-cross,0)
 face=crest-1.25*toward_cup**2/(1.5**2+toward_cup**2)-1.65*outer**2/(.8**2+outer**2)
 def smooth(q):q=np.clip(q,0,1);return q*q*(3-2*q)
 a=np.arctan2(np.sin(theta-2.82),np.cos(theta-2.82));return_lift=np.exp(-(a/.25)**2)*PchipInterpolator([0,.62,.76,.85,.92,1],[0,0,.15,.45,.95,.70])(t)*(1+.18*np.clip(a/.25,-1,1))
 target=face.reshape(t.shape)+return_lift
 blend=np.exp(-(np.arctan2(np.sin(theta-2.57),np.cos(theta-2.57))/.58)**4)*smooth(t/.35)
 dz=blend*(target-v[:,:,2]);v[:,:,2]+=dz
 surface=tm.Trimesh(v.reshape(-1,3),ff,process=False);np.savez_compressed(OUT/f'flower-{i+1}-authored-middle.npz',vertices=surface.vertices,faces=surface.faces)
 display=tm.Trimesh(surface.vertices,np.vstack([surface.faces,surface.faces[:,::-1]]),process=False);cap=tm.load(ROOT/f'build/botanical-carved-centres-v4-2026-11-23/flower-{i+1}-seedhead.stl')
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(f'Principal{i+1} · broad turned blade V24 OPEN artist control · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{i+1}-actual-views.png');plt.close(fig)
 records.append({'flower':i+1,'input_middle_sha256':hashlib.sha256(raw).hexdigest(),'XY_changed':False,'named_broad_blade_angle_rad':angle,'angular_half_width_rad':width,'whole_longitudinal_stations':stations,'z_change_mm':change,'max_z_change_mm':float(abs(dz).max()),'source_note':'FLR whole curved transverse face feeding actual returned lip; depths authored, source projection unchanged.','whole_crest_curve_px':curve_px.tolist(),'crest_z_mm':crest_z,'not_bounded_overlay':True})
(OUT/'study.json').write_text(json.dumps({'status':'OPEN two-sided actual triangle study only','records':records,'not_printable':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
