"""AUTHOR alternative whole petal construction, not approved source recovery.

R1's rectangular free boundaries made a mechanical rose; rejected. This uses
complete rounded-domain petal bodies, unequal broad cups and outer shoulders.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm,triangle
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-BLR-rounded-petals-r3-2026-11-23';O.mkdir(exist_ok=True)
F=.0944206008583691
axis=np.array([0,.82,.573]);axis/=np.linalg.norm(axis);ex=np.array([1,0,0]);ey=np.cross(axis,ex)
# Complete unequal proposals about a shared botanical growth direction.
# Back cups and foreground wraps differ in width, depth and crown turn.
specs=[('rear-arch',92,10.2,4.2,1.20,.30,.10,.10),
 ('rear-left',158,9.0,4.15,.78,.20,.15,-.12),
 ('rear-right',30,9.2,4.25,.79,.25,.10,.14),
 ('left-outside',198,9.6,5.25,.87,.25,.12,-.12),
 ('left-foreground',240,9.75,5.4,.91,.38,.18,.13),
 ('front-whole',279,9.35,5.6,.92,.34,.22,-.09),
 ('right-outside',328,9.55,5.35,.88,.35,.13,.17),
 ('inner-rear',98,9.3,3.0,1.05,.25,.13,-.06),
 ('inner-left',163,8.1,2.75,.79,.20,.14,.09),
 ('inner-right',8,8.65,3.0,.76,.30,.18,-.10)]

def petal(spec):
 name,ang,H,R,spread,roll,asym,twist=spec
 # Elliptical chart: complete sides curve around the crown, instead of
 # rectangular strip boundaries with straight cut ends.
 theta=np.linspace(0,2*np.pi,220,endpoint=False)
 outline=np.c_[np.cos(theta),np.sin(theta)]
 data=triangle.triangulate({'vertices':outline,'segments':np.c_[np.arange(len(outline)),np.roll(np.arange(len(outline)),-1)]},'pq26a.0008Q')
 uv=data['vertices'];ff=data['triangles'];x=uv[:,0];v=(uv[:,1]+1)/2
 # Chart width is naturally narrow at root/top and broad through shoulders.
 angle=np.deg2rad(ang)+spread*x*(.8+.2*v)+twist*np.sin(np.pi*v)
 radial=PchipInterpolator([0,.2,.45,.68,.85,1],[.24,1.25,.72*R,R,.99*R,.88*R])(v)
 radial*=1-.08*x*x+.025*x*np.sin(np.pi*v)
 turn=np.clip((v-.78)/.22,0,1);turn=turn*turn*(3-2*turn)
 radial+=roll*turn*(1-.45*x*x)
 h=H*v-.28*np.sin(np.pi*v)**2+asym*x*np.sin(np.pi*v)
 h-=.20*turn*(1-.5*x*x)
 middle=h[:,None]*axis+(radial*np.cos(angle))[:,None]*ex+(radial*np.sin(angle))[:,None]*ey
 # Actual PL area-weighted normals define both complete curved faces.
 surf=tm.Trimesh(middle,ff,process=False);n=surf.vertex_normals
 thick=.26+.14*np.sin(np.pi*v)**2
 front=middle+n*thick[:,None]/2;back=middle-n*thick[:,None]/2
 N=len(middle);verts=[front,back];faces=[ff,ff[:,::-1]+N]
 boundary=np.arange(len(outline));p=middle[boundary];bn=n[boundary];rad=thick[boundary]/2
 tangent=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
 outward=np.cross(tangent,bn);outward/=np.linalg.norm(outward,axis=1)[:,None]
 prev=boundary
 for k in range(1,9):
  t=np.pi*k/9;ring=p+np.cos(t)*bn*rad[:,None]+np.sin(t)*outward*rad[:,None]
  offset=sum(map(len,verts));ids=np.arange(offset,offset+len(p));verts.append(ring)
  nxt=np.roll(np.arange(len(p)),-1)
  faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]]);prev=ids
 ids=boundary+N;nxt=np.roll(np.arange(len(p)),-1)
 faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]])
 m=tm.Trimesh(np.vstack(verts),np.vstack(faces),process=False);m.fix_normals()
 return m

meshes=[petal(s)for s in specs];raw=tm.util.concatenate(meshes);lo,hi=raw.bounds
targetlo=np.array([(958-627)*F,(628-991)*F,1.4]);targethi=np.array([(1078-627)*F,(628-874)*F,7.7]);scale=(targethi-targetlo)/(hi-lo)
for m,s in zip(meshes,specs):
 m.vertices=(m.vertices-lo)*scale+targetlo
 np.savez_compressed(O/(s[0]+'-exact.npz'),vertices=m.vertices,faces=m.faces)
raw=tm.util.concatenate(meshes);np.savez_compressed(O/'raw-whole-exact.npz',vertices=raw.vertices,faces=raw.faces)
try:m=tm.boolean.union(meshes,engine='manifold');operation='manifold union, no sculptural smoothing'
except Exception as e:m=raw;operation='union failed '+repr(e)
np.savez_compressed(O/'whole-bud-exact.npz',vertices=m.vertices,faces=m.faces);m.export(O/'BLR-rounded-petals-r3.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('R3 rounded whole petal construction · ALTERNATIVE/UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED construction/alternativeconcept; not source restoration or geometry pass','predecessor':'R2 unselected short foreground bodies exposed long spoon-shaped rear faces; R3 reauthors whole foreground heights for broad wrapping bodies. R1 maker rejected: cylindrical regularity, straight rectangular side boundaries and mechanical visible root. R1 is not selected.','construction':'10 complete rounded-chart unequal cupped petal volumes, independently curved normals/reverses, rounded3D edges. No sourceheightfield, core, visible base filler or texture. Complete body ownership/count/depth are artistic hypothesis, no source recovered anatomy or silhouette claim. Needs independent conceptual/source fidelity assessment before integration.','specs':specs,'axis':axis.tolist(),'affine_placement':{'from_bounds':[lo.tolist(),hi.tolist()],'scale':scale.tolist(),'to_bounds':m.bounds.tolist()},'operation':operation,'inventory_only':{'vertices':len(m.vertices),'faces':len(m.faces),'closed':bool(m.is_watertight)},'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(operation,flush=True)
