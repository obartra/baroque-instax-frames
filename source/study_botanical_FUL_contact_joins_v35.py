"""Actual petal-to-petal continuations, not arbitrary downward hiding.

Two inferred side ends meet an existing neighbour's actual triangle interior.
No extra closure pad, clipping plane, deleted petal or filled outside envelope.
The whole new visible result remains unapproved.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
B=ROOT/'build/botanical-FUL-whole-petals-v35-base-surface-2026-11-23';OUT=ROOT/'build/botanical-FUL-contact-joins-v35-surface-2026-11-23';OUT.mkdir(exist_ok=True)
names=['upper-broad-petal','right-broad-returned-petal','lower-turned-petal','left-lower-fan','left-upper-petal'];units={};inputs=[]
for name in names:
 p=B/f'{name}-authored-middle.npz';d=np.load(p);units[name]=[d['vertices'].copy().reshape(150,200,3),d['faces']];inputs.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
records=[]
for from_name,to_name in [('right-broad-returned-petal','lower-turned-petal'),('left-upper-petal','upper-broad-petal')]:
 v,ff=units[from_name];target,tf=units[to_name];targetflat=target.reshape(-1,3)
 # This target subdomain is used only to locate the joint. The complete
 # neighbour remains in the assembly, including all tips and boundaries.
 tgrid,sgrid=np.meshgrid(np.linspace(0,1,150),np.linspace(0,1,200),indexing='ij');eligible=(tgrid>.02)&(tgrid<.98)&(sgrid>.02)&(sgrid<.98);keep=np.all(eligible.ravel()[tf],axis=1);targetmesh=tm.Trimesh(targetflat,tf[keep],process=False)
 original=v.copy(); query=original.reshape(-1,3)
 closest,distance,face=tm.proximity.closest_point(targetmesh,query);closest=closest.reshape(v.shape)
 # Approach the adjacent actual surface through its full side-band, rather
 # than translating the old side tangent unchanged. A small hidden underlap
 # makes this an overlap, not coincident zero-thickness boundary matching.
 closest[:,:,2]-=.16
 s=np.linspace(0,1,200)[None,:];t=np.linspace(0,1,150)[:,None];weight=smooth((s-.72)/.28)*smooth((t-.10)/.20)
 # Leave a small original derivative to prevent many terminal rows collapsing
 # onto a single closest-point endpoint. Neither this nor closure is approval.
 weight*=.96
 v[:]=(1-weight[:,:,None])*original+weight[:,:,None]*closest
 change=v-original
 records.append({'from':from_name,'to':to_name,'search':'entire side-band projected to exact neighbouring triangles, all neighbour geometry retained','max_applied_translation_mm':float(np.linalg.norm(change,axis=2).max()),'side_blend_s':[.72,1.0],'underlap_z_mm':.16,'target_weight':.96})

meshes=[]
for name in names:
 v,ff=units[name];m=tm.Trimesh(v.reshape(-1,3),ff,process=False);np.savez_compressed(OUT/f'{name}-authored-middle.npz',vertices=m.vertices,faces=m.faces);m.export(OUT/f'{name}-open-middle.ply');meshes.append(tm.Trimesh(m.vertices,np.vstack([ff,ff[:,::-1]]),process=False))
cap=tm.load(ROOT/'build/botanical-carved-centres-v4-2026-11-23/flower-1-seedhead.stl');meshes.append(cap)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V35 actual shared petal contacts · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN unapproved new contact geometry','inputs':inputs,'joint_proposals':records,'note':'No whole-silhouette preservation or acceptance inferred. Actual side continuations now meet neighbour triangles before closure; the new contacts and remaining narrow-return form require whole/source review. Exact SDF closure still pending.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
