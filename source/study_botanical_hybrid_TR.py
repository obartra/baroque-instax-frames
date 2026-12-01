"""Anatomical whole-face alternative: retain C-return pose and pose its flanges.

This is not an overlaid object or a new outline. The actual continuous middle
surface blends complete source-owned secondary faces into the primary body.
All hidden sections/depths remain artist proposals.
"""
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator,RBFInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-hybrid-TR-v1-2026-11-23';OUT.mkdir(exist_ok=True)
A=ROOT/'build/botanical-whole-TR-bodies-v3-2026-11-23';B=ROOT/'build/botanical-multi-axis-TR-v1-2026-11-23'
packet=json.loads((A/'source-contract.json').read_text());poses=json.loads((B/'study.json').read_text());records=[]
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
def curve(path):
 line=world(path);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];k/=k[-1];return CubicSpline(k,line,bc_type='natural'),k
def curve_distance(c,xy):
 ts=np.linspace(0,1,1400);_,ix=cKDTree(c(ts)).query(xy);t=ts[ix]
 for _ in range(10):
  delta=c(t)-xy;one=c(t,1);two=c(t,2);denom=np.sum(one*one+delta*two,axis=1);step=np.sum(delta*one,axis=1)/np.where(abs(denom)>1e-10,denom,1e-10);t=np.clip(t-np.clip(step,-.02,.02),0,1)
 return np.linalg.norm(xy-c(t),axis=1)
for body in packet['bodies']:
 ident=body['id'];d=np.load(A/f'{ident}-authored-chart.npz');xy,ff,za=d['xy'],d['faces'],d['z'];controls=[];values=[]
 for pose in next(p for p in poses['bodies'] if p['id']==ident)['pose_controls']:
  c,k=curve(pose['path_px']);ts=np.linspace(0,1,65);pp=c(ts);tangent=c(ts,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];height=PchipInterpolator(k,pose['authored_z_mm']);left,right=pose['left_right_section_delta_mm']
  import shapely
  poly=shapely.Polygon(world(body['proposed_closed_visible_body_projection_px']))
  for j,t in enumerate(ts):
   for side in [-1,-.5,0,.5,1]:
    p=pp[j]+normal[j]*pose['half_width_mm']*side
    if not poly.contains(shapely.Point(p)):continue
    controls.append(p);values.append(height(t)+(left if side<0 else right)*abs(side)**1.5*np.sin(np.pi*t)**.7)
 zb=RBFInterpolator(np.array(controls),np.array(values),kernel='thin_plate_spline',smoothing=.5)(xy)
 main=next(p for p in body['paths'] if p['class']=='PRIMARY_BLADE_DIRECTION');c,_=curve(main['source_direction_px']);dm=curve_distance(c,xy)
 ds=np.full(len(xy),np.inf)
 for path in body['paths']:
  if path['class'].startswith('SUBORDINATE'):
   c,_=curve(path['source_direction_px']);ds=np.minimum(ds,curve_distance(c,xy))
 w=np.clip((dm-ds-.10)/.65,0,1);w=w*w*w*(10+w*(-15+6*w));z=za+w*(zb-za)
 mesh=rounded_height_lamina(np.c_[xy,z],ff,.65);mesh.export(OUT/f'{ident}-whole-gathering.stl');np.savez_compressed(OUT/f'{ident}-authored-middle.npz',vertices=np.c_[xy,z],faces=ff,source_face_blend=w)
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(ident+' · primary return + whole unequal flange faces · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'{ident}-actual-views.png');plt.close(fig)
 records.append({'id':ident,'primary_source_sha256':hashlib.sha256((A/f'{ident}-authored-chart.npz').read_bytes()).hexdigest(),'secondary_pose_source_sha256':hashlib.sha256((B/'study.json').read_bytes()).hexdigest(),'construction':'Actual single continuous middle surface, quintic whole-face transition using distances to distinct source anatomical directions, no XY domain change or extra layer','distance_transition_mm':[.10,.75],'mesh_sha256':hashlib.sha256((OUT/f'{ident}-whole-gathering.stl').read_bytes()).hexdigest()});print(ident,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED primary+flange whole-face candidate','source_sha256':hashlib.sha256((A/'source-contract.json').read_bytes()).hexdigest(),'bodies':records,'no_source_luminance_or_texture':True,'printed':False,'open':['Exact anatomical transition and installed contacts unreviewed','Source widths/hidden backs not inferred manufacturing truth']},indent=2)+'\n')
