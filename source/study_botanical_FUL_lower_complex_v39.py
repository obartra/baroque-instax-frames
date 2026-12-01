"""Whole lower fan/crown/outside face, with explicitly inferred organic overlap.

Changes complete longitudinal side sections, not terminal height flags.
No added padding, clipping or old side-end approval inherited.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
B=ROOT/'build/botanical-FUL-contact-joins-v35-surface-2026-11-23';OUT=ROOT/'build/botanical-FUL-lower-complex-v39-surface-2026-11-23';OUT.mkdir(exist_ok=True)
meshes=[];records=[];f=.0944206008583691
for p in sorted(B.glob('*-authored-middle.npz')):
 d=np.load(p);v=d['vertices'].copy().reshape(150,200,3);ff=d['faces'];old=v.copy()
 if p.name.startswith('left-lower-fan'):
  # A broad side surface is posed through the internal crown and the whole
  # lower material. The hidden proximal side runs below neighbouring face;
  # only the distal crown/roll becomes exposed. Numeric Z is authored.
  px=np.array([[201,291],[202,310],[204,334],[197,348],[178,373],[181,370]],float)
  xy=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f];z=[4.45,4.5,5.35,7.05,5.35,5.15];stations=[0,.30,.62,.78,.91,1];t=np.linspace(0,1,150);s=np.linspace(0,1,200)
  boundary=np.c_[CubicSpline(stations,xy,axis=0,bc_type='natural')(t),CubicSpline(stations,z,bc_type='natural')(t)]
  weight=np.clip((.32-s)/.32,0,1);weight=weight*weight*(3-2*weight)
  v+=(boundary-v[:,0,:])[:,None,:]*weight[None,:,None]
  # Unequal curved outside section has a mild transverse turn, not a long
  # raised fin. It fades in through the real distal blade, not its root.
  q=np.clip((t-.58)/.30,0,1);q=q*q*(3-2*q)
  v[:,:,2]-=.22*q[:,None]*np.sin(np.pi*np.minimum(s/.32,1))[None,:]
 np.savez_compressed(OUT/p.name,vertices=v.reshape(-1,3),faces=ff);m=tm.Trimesh(v.reshape(-1,3),ff,process=False);m.export(OUT/p.name.replace('-authored-middle.npz','-open-middle.ply'));meshes.append(tm.Trimesh(m.vertices,np.vstack([ff,ff[:,::-1]]),process=False));records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'max_delta_mm':float(np.linalg.norm(v-old,axis=2).max())})
cap=tm.load(ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl');meshes.append(cap)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V39 lower whole fan/roll/overlap proposal · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN unapproved new lower complex','inputs':records,'source_anatomy_contract':'quality/source-FUL-lower-return-anatomy-2026-11-23/frozen-source-anatomy-and-XY-sections.json','note':'Whole longitudinal lower-fan side/outer face; not inferred anatomical truth or new automatic petal count. All other V35 geometry remains unapproved, not a chosen whole master.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
