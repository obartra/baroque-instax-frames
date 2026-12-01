"""Explicit source-located 3D pose deformation, preserving folded layers.

F(x,y,z)=(x,y,z+d(x,y)): no assignment of all overlapping sheets to one Z.
Landmark target Z is author inference. This OPEN study is not a solid/approval.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-pose-shear-v27-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-principal-turns-v21-2026-11-23/flower-1-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];mesh=tm.Trimesh(v,ff,process=False);f=.0944206008583691
controls=[(234,307,5.25),(247,314,5.75),(261,323,6.55),(242,334,6.40),(266,328,6.80),(277,324,7.10),(283,324,7.00),(292,332,6.75),(278,335,6.85),(278,349,5.8),(289,342,5.95),(300,326,6.6)]
px=np.array(controls,float);q=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f]
locations,ray,face=mesh.ray.intersects_location(np.c_[q,np.full(len(q),50.)],np.tile([0,0,-1.],(len(q),1)),multiple_hits=True)
reference=[];registered=[];records=[]
for j,(xy,rec) in enumerate(zip(q,controls)):
 hit=locations[ray==j]
 if len(hit):
  xyz=hit[np.argmax(hit[:,2])];mode='highest exact vertical triangle hit'
 else:
  _,ix=cKDTree(v[:,:2]).query(xy);xyz=v[ix];mode='nearest exact middle vertex; NOT surface hit at requested source point'
 registered.append(xyz[:2]);reference.append(xyz[2]);records.append({'requested_source_px':list(rec[:2]),'registered_actual_source_px':[float(xyz[0]/f+627),float(628-xyz[1]/f)],'registration':mode,'source_to_registration_distance_mm':float(np.linalg.norm(xyz[:2]-xy)),'original_z_mm':float(xyz[2]),'author_target_z_mm':rec[2]})
registered=np.array(registered);delta=px[:,2]-reference
# These anchor rows identify the unaffected neighbouring fields and cup roots.
# They are deformation controls only, not an inferred geometric boundary.
anchors=np.array([[201,280],[225,292],[246,292],[270,288],[300,290],[318,302],[312,316],[242,370],[218,380],[198,375],[210,335],[225,352]],float)
axy=np.c_[(anchors[:,0]-627)*f,(628-anchors[:,1])*f]
rbf=RBFInterpolator(np.vstack([registered,axy]),np.r_[delta,np.zeros(len(axy))],kernel='thin_plate_spline',smoothing=.004)
xy=v[:,:2];drawing=np.c_[xy[:,0]/f+627,628-xy[:,1]/f];theta=np.arctan2(drawing[:,1]-280,drawing[:,0]-201);radius=np.linalg.norm(xy-np.array([(201-627)*f,(628-280)*f]),axis=1)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
a=np.arctan2(np.sin(theta-.62),np.cos(theta-.62));window=smooth((.90-abs(a))/.20)*smooth((radius-3.2)/1.5)
dz=rbf(xy)*window;v[:,2]+=dz
mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=v,faces=ff);mesh.export(OUT/'FUL-open-middle.ply')
display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False);cap=tm.load(ROOT/'build/botanical-carved-centres-v4-2026-11-23/flower-1-seedhead.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V27 whole 3D pose shear · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN unapproved 3D pose study','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Continuous vertical shear F(x,y,z)=(x,y,z+d(x,y)), all projected layers get identical change. Does not replace surfaces by targetZ(XY). Continuous map is bijective but new piecewise triangles still require exact intersection audit.','controls':records,'unaffected_anchors_source_px':anchors.tolist(),'all_Z_inferred_not_source_measured':True,'XY_faces_unchanged':True,'max_delta_mm':float(abs(dz).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
