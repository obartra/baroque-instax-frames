"""AUTHOR diagnostic combination: whole FUT6 plus bounded A4 centre operation.
This is new visible geometry, not an inherited art or manufacturing pass.
The full A4 crown is rigidly lowered .35mm; no grain is cropped or removed.
"""
from pathlib import Path
import json, hashlib, numpy as np, trimesh as tm, shapely
from matplotlib.tri import Triangulation
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

O=ROOT/'build/botanical-FUT-combined-whole-v7-2026-11-23';O.mkdir(exist_ok=True)
B=ROOT/'build/botanical-FUT-medium-left-pose-v6-2026-11-23'
A=ROOT/'build/botanical-FUT-source-grains-a4-2026-11-23'
M=ROOT/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/FUT-authored-middle.npz'
F=.0944206008583691
old=np.load(M);rv=old['vertices'];rf=old['faces'];finder=Triangulation(rv[:,0],rv[:,1],rf).get_trifinder()
meta=json.loads((A/'body-centre-operation.json').read_text());outline=np.array(meta['source_operation_outline_px'])
poly=shapely.Polygon(np.c_[(outline[:,0]-627)*F,(628-outline[:,1])*F])
fc=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json'
edge=np.array(json.loads(fc.read_text())['study_visible_body_projection_px']);fulpoly=shapely.Polygon(np.c_[(edge[:,0]-627)*F,(628-edge[:,1])*F])
center=np.array([(281-627)*F,(628-162)*F])
def quintic(a):
 a=np.clip(a,0,1);return a*a*a*(10-15*a+6*a*a)
def operation(v):
 xy=v[:,:2];points=shapely.points(xy);inside=shapely.covers(poly,points)
 w=np.where(inside,quintic(shapely.distance(points,poly.boundary)/.35),0.)
 signed=shapely.distance(points,fulpoly.boundary)*np.where(shapely.covers(fulpoly,points),1.,-1.)
 w*=quintic((-signed-.56)/.25);active=w>0;delta=np.zeros(len(v));q=xy[active]
 ids=finder(q[:,0],q[:,1]);assert np.all(ids>=0)
 t=rv[rf[ids]];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q-a
 den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;z=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den
 reference=t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+z*(t[:,2,2]-t[:,0,2])
 dx=(q[:,0]-center[0])/2.35;dy=(q[:,1]-center[1])/2.05
 target=3.33-.08*(dx*dx+dy*dy)+.055*dx-.20*dy+.035*dx*dy
 delta[active]=w[active]*np.minimum(0,target-reference)
 return delta,w
d=np.load(B/'body-exact-solid.npz');v=d['vertices'].copy();delta,w=operation(v);v[:,2]+=delta
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=d['faces'])
t=np.load(B/'FUT-authored-middle.npz');q=t['vertices'].copy();dq,_=operation(q);q[:,2]+=dq
np.savez_compressed(O/'FUT-authored-middle.npz',vertices=q,faces=t['faces'])
c=np.load(A/'FUT-centre-exact.npz');cv=c['vertices'].copy();cv[:,2]-=.35
np.savez_compressed(O/'centre-exact-solid.npz',vertices=cv,faces=c['faces'])
np.savez_compressed(O/'bounded-root-operation.npz',native_delta_Z=delta,weight=w,middle_delta_Z=dq,source_outline=outline)
body=tm.Trimesh(v,d['faces'],process=False);cap=tm.Trimesh(cv,c['faces'],process=False)
body.export(O/'FUT-body-v7.stl');cap.export(O/'FUT-centre-v7.stl')
u=np.load(ROOT/'build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz');uv=u['vertices'].copy();uv[:,2]-=1.5;ful=tm.Trimesh(uv,u['faces'],process=False)
views=[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('rake left',90,-90,[.94,0,.342]),('rake right',90,-90,[-.94,0,.342]),('reverse',-65,-90,None),('low front',5,-90,None),('low rear',5,90,None)]
for mode in ['whole','paired','ownership']:
 fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=150)
 for ax,(title,e,a,l) in zip(axs.flat,views):
  items=[(body,np.array([.60]*3)),(cap,np.array([.60]*3))]
  if mode=='ownership':items=[(body,np.array([.30,.55,.73])),(cap,np.array([.80,.57,.27]))]
  if mode=='paired':items.append((ful,np.array([.60]*3)))
  render(ax,items,e,a,width=1000,light_direction=l);ax.set_title(title)
 fig.suptitle('FUT7 complete combination — UNAPPROVED, rigid crown −0.35mm');fig.tight_layout();fig.savefig(O/(mode+'-actual-eight.png'));plt.close(fig)
sections=[];fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=150)
for ax,sy in zip(axs.flat,[148,160,174,179,185,195]):
 for mesh,color,name in [(body,'#4386ae','body'),(cap,'#bd812c','centre')]:
  lines=tm.intersections.mesh_plane(mesh,[0,1,0],[0,(628-sy)*F,0])
  sections.append({'source_Y':sy,'component':name,'segments_mm':lines.tolist()})
  for line in lines:ax.plot(line[:,0],line[:,2],color=color,lw=.6)
 ax.set_title(f'Y {sy}');ax.set_aspect('equal');ax.grid(alpha=.2)
fig.suptitle('Exact raw triangle sections, same millimetres on X/Z — UNAPPROVED');fig.tight_layout();fig.savefig(O/'raw-equal-mm-sections.png');plt.close(fig)
(O/'raw-section-segments.json').write_text(json.dumps(sections))
inputs=[B/'body-exact-solid.npz',B/'FUT-authored-middle.npz',A/'FUT-centre-exact.npz',A/'body-centre-operation.json',M,fc]
(O/'study.json').write_text(json.dumps({'status':'AUTHOR diagnostic, no selfapproval; original A4 upper ring and peripheral anatomy not claimed corrected','operation':'FUT6 whole body/middle preserved XY/faces, same frozen A4 reference-dependent downward delta evaluated on new geometry, not topology-index transfer. Full A4 centre rigidly lowered .35mm. No component/face removal, no new common seat, union or wall certificate. All new visible relationship requires independent whole review.','centre_delta_Z_mm':-.35,'body_delta_range_mm':[float(delta.min()),float(delta.max())],'inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in inputs],'outputs':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in O.glob('*exact-solid.npz')},'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('FUT7 diagnostic complete',flush=True)
