"""A true transverse side roll of an entire lower petal lamina.

The full side section bends with a moving frame; no tip-only Z flag, narrow
added ribbon, clipped edge or extra support geometry. New artist hypothesis.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.integrate import cumulative_trapezoid
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
B=ROOT/'build/botanical-FUL-contact-joins-v35-surface-2026-11-23';OUT=ROOT/'build/botanical-FUL-side-roll-v40-surface-2026-11-23';OUT.mkdir(exist_ok=True)
meshes=[];records=[]
for p in sorted(B.glob('*-authored-middle.npz')):
 if p.name.startswith('left-lower-fan'):p=ROOT/'build/botanical-FUL-whole-petals-v40-base-surface-2026-11-23'/p.name
 d=np.load(p);v=d['vertices'].copy().reshape(150,200,3);ff=d['faces'];old=v.copy()
 if p.name.startswith('left-lower-fan'):
  col=44;s=np.linspace(0,1,200);t=np.linspace(0,1,150);base=v[:,col].copy();edge=v[:,0]-base;L=np.linalg.norm(edge,axis=1);unit=edge/np.maximum(L[:,None],1e-9);longitudinal=np.gradient(base,axis=0);normal=np.cross(longitudinal,unit);normal/=np.linalg.norm(normal,axis=1,keepdims=True);normal[normal[:,2]<0]*=-1
  envelope=np.sin(np.pi*np.clip((t-.45)/.55,0,1))**1.3
  qgrid=np.linspace(0,1,2000);theta=np.deg2rad(140)*envelope[:,None]*(qgrid*qgrid*(3-2*qgrid))[None,:];cx=cumulative_trapezoid(np.cos(theta),qgrid,axis=1,initial=0);cz=cumulative_trapezoid(np.sin(theta),qgrid,axis=1,initial=0)
  q=(s[col]-s[:col+1])/s[col]
  for i in range(150):
   x=np.interp(q,qgrid,cx[i]);z=np.interp(q,qgrid,cz[i]);residual=old[i,:col+1]-(base[i]+edge[i]*q[:,None]);v[i,:col+1]=base[i]+L[i]*(unit[i]*x[:,None]+normal[i]*z[:,None])+residual
 np.savez_compressed(OUT/p.name,vertices=v.reshape(-1,3),faces=ff);m=tm.Trimesh(v.reshape(-1,3),ff,process=False);m.export(OUT/p.name.replace('-authored-middle.npz','-open-middle.ply'));meshes.append(tm.Trimesh(m.vertices,np.vstack([ff,ff[:,::-1]]),process=False));records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'max_delta_mm':float(np.linalg.norm(v-old,axis=2).max())})
cap=tm.load(ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl');meshes.append(cap)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V40 whole transverse side roll · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN UNAPPROVED whole side-roll interpretation','inputs':records,'construction':'Lower left fan original whole face receives moving-frame transverse curl across first44of200columns. Angle max140deg, longitudinal envelope starts t.45 and ends t1. Complete blade/front/edge/returned side changes together, not a separate tongue. All numeric pose/Z inferred.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
