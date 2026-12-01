"""Whole returned fan lamina proposal from observed free-margin arc.

The free margin constrains the outer reach at the shoulder; the actual terminal
returns inward over it. Root/contact continuation and all 3D poses are authored.
This is not a height extrusion of a closed face mask.
"""
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-M1-B-fan-v2-surface-2026-11-23';OUT.mkdir(exist_ok=True)
f=.0944206008583691
edge=np.array([[79.5,290],[77,285.5],[75.5,286],[76.5,289],[72,292.5],[69,292.5],[65.5,290],[65,288.5],[62,292.5],[58,294.5],[57,293.5],[54.5,294],[55.5,301],[53,303.5],[47,304.5],[43,302.5],[37,295.5],[33.5,293],[31.5,288],[31.5,279],[33.5,273],[27.5,268],[26.5,265],[27.5,262],[27.5,255],[30.5,250],[35,245.5],[40,242.5],[44,241.5],[45.5,238],[48,235.5],[59.5,232],[57.5,229],[56.5,224],[57.5,221],[61,216.5],[65,214.5],[74,214.5],[77,216.5],[79.5,216]],float)
# This source arc is a target for reach, not a cutting polygon. Smooth below
# pixel-scale corners before defining the deliberately returned 3D terminal.
k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];k/=k[-1];s=np.linspace(0,1,320);curve=CubicSpline(k,edge,axis=0,bc_type='natural');target=curve(s)
root=np.array([101,275]);tt=np.linspace(.0001,1,150);t=tt[:,None]
q=PchipInterpolator([0,.25,.55,.82,.91,1],[0,.30,.69,1,.99,.86])(t)
xy_px=root[None,None,:]+q[:,:,None]*(target-root)[None,:,:]
crest=PchipInterpolator([0,.18,.35,.55,.73,.88,1],[6.0,6.4,6.9,7.5,7.3,6.5,6.0])(s)
zz=5.0+(crest[None,:]-5.0)*PchipInterpolator([0,.25,.55,.82,.91,1],[0,.15,.55,1,.98,.65])(t)
# Broad unequal face gathering; not narrow repeated fine veins.
zz+=.17*np.cos(np.pi*(2*s+.25))[None,:]*np.sin(np.pi*t)**1.1
v=np.concatenate([np.stack([(xy_px[:,:,0]-627)*f,(628-xy_px[:,:,1])*f],axis=2),zz[:,:,None]],axis=2)
n,m=v.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c,d=[u.ravel() for u in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c],np.c_[a,c,d]]);mesh=tm.Trimesh(v.reshape(-1,3),ff,process=False);np.savez_compressed(OUT/'authored-middle.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'open-middle.ply');display=tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False)
base=np.load(ROOT/'build/botanical-M1-B-folded-v1-surface-2026-11-23/upper-hood-middle.npz');hood=tm.Trimesh(base['vertices'],np.vstack([base['faces'],base['faces'][:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3)),(hood,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('M1-B whole terminal fan + hood · OPEN actual author surfaces · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN two-sided author study only','observed_free_arc_px':edge.tolist(),'proposed_hidden_root_px':root.tolist(),'root_is_author_proposal':True,'not_source_luminance_height_field':True,'terminal_returns_after_maximum_observed_reach':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
