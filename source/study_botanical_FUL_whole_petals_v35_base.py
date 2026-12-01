"""New explicit five-whole-petal interpretation, not annular height overwrite.

The modern source does not prove organ count/hidden continuations. This artist
proposal assigns complete visible margin arcs and inferred concealed roots to
whole folded fans. Review the complete volume; no predecessor pass is inherited.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-whole-petals-v35-base-surface-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'build/volumetric-botanical-v19-2026-11-22/source-flower-boundaries.json';record=json.loads(P.read_text());edge=np.array(record['flowers'][0]['outline_px'],float);f=.0944206008583691
def world(p):p=np.asarray(p);return np.stack([(p[...,0]-627)*f,(628-p[...,1])*f],axis=-1)
# Five constructive whole-petal hypotheses, NOT a source-certified petal count.
indices=[list(range(78,84))+list(range(13)),list(range(12,37)),list(range(36,49)),list(range(48,64)),list(range(63,79))]
names=['upper-broad-petal','right-broad-returned-petal','lower-turned-petal','left-lower-fan','left-upper-petal']
crest_z=[[6.8,7.5,7.3,7.85,7.1],[7.1,6.7,6.9,7.05,6.9,6.6,6.7,6.9,7.1,7.0,6.8,6.4],[6.4,6.8,6.4,6.1,6.5],[6.7,6.5,6.9,7.0,6.8],[6.8,7.05,6.7,6.3,6.6]]
roots=[[201,280]]*5
meshes=[];records=[];s=np.linspace(0,1,200);tt=np.linspace(0,1,150);stations=[0,.30,.62,.78,.91,1]
for j,(ids,name) in enumerate(zip(indices,names)):
 arc=edge[ids];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))];k/=k[-1]
 outerpx=CubicSpline(k,arc,axis=0,bc_type='natural')(s);outer=world(outerpx);root=world(np.array(roots[j]))
 if j==1:
  direction=roots[j]-arc;direction=direction/np.linalg.norm(direction,axis=1,keepdims=True)
  cp=arc+direction*(.55/f)
  cp[-7:]=[[300,333],[296,340],[283,324],[277,324],[266,328],[254,331],[242,334]]
  crest=world(CubicSpline(k,cp,axis=0,bc_type='natural')(s))
 else:
  direction=root-outer;direction/=np.linalg.norm(direction,axis=1,keepdims=True)
  inset=(.22+.08*np.sin(np.pi*s)) if j==3 else (.45+.25*np.sin(np.pi*s)+.10*np.sin(3*np.pi*s+j))
  crest=outer+inset[:,None]*direction
 lower_fold=np.exp(-(s/.11)**2) if j==3 else np.zeros_like(s)
 crest+=lower_fold[:,None]*np.array([.28,.48])
 # A finite hidden root row under the centre, then a whole broad face,
 # shoulder, outside face, and actual terminal returned continuation.
 direction=outer-root;direction/=np.linalg.norm(direction,axis=1,keepdims=True)
 inner=root+direction*1.05
 returned=outer+.30*(crest-outer)
 lower_return=np.zeros_like(s)
 returned+=lower_fold[:,None]*np.array([.22,.16])
 side_return=np.zeros_like(s)
 returned+=side_return[:,None]*np.array([.45,-1.15])
 rows=np.stack([inner,inner+.30*(crest-inner),inner+.80*(crest-inner),crest,outer,returned])
 xy=CubicSpline(stations,rows,axis=0,bc_type='natural')(tt)
 # Whole-petal side continuations are inferred below the neighbouring body,
 # rather than leaving radial cut-through gaps. Visible outer arcs stay fixed.
 cross=np.gradient(xy,axis=1);cross/=np.maximum(np.linalg.norm(cross,axis=2,keepdims=True),1e-10)
 edge_weight=np.exp(-(s/.12)**2)*(-1)+np.exp(-((1-s)/.12)**2)
 long_weight=np.sin(np.pi*np.minimum(tt/.91,1))**1.5
 xy+=.80*long_weight[:,None,None]*edge_weight[None,:,None]*cross
 cz=PchipInterpolator(np.linspace(0,1,len(crest_z[j])),crest_z[j])(s)
 if j==0:cz+=.55*np.sin(np.pi*s)**.7
 cz+=.32*lower_fold
 span=np.linalg.norm(crest-outer,axis=1)
 depth=((.25+.08*np.sin(np.pi*s)) if j==3 else (.45+.20*np.sin(np.pi*s))) if j!=1 else (.20+.85*np.minimum(span/2.,1)**1.3)
 depth+=.28*lower_fold
 # Neither a generic perimeter bead nor source brightness: unequal authored
 # whole longitudinal sections. Complete petal ownership is open to rejection.
 zrows=np.stack([np.full(len(s),4.35+.05*j),4.35+.05*j+.10*np.sin(np.pi*s),cz-1.0,cz,cz-depth,cz-depth-(.12+.20*np.minimum(span/.8,1))])
 zrows[-1]+=1.70*lower_return
 zrows[-1]+=.80*side_return
 zrows[-1]+=.18*lower_fold
 zrows[-2]+=.10*lower_return
 z=CubicSpline(stations,zrows,axis=0,bc_type='natural')(tt)
 z+=.13*np.sin(np.pi*tt[:,None])**1.4*np.sin(np.pi*(s[None,:]-.25*j))
 z+=.18*np.sin(np.pi*tt[:,None])**1.2*(2*s[None,:]-1)
 # Explicit cyclic local overlap: start margin passes beneath the preceding
 # whole petal's end. No trimming/deleting petal material or rim cover band.
 q=np.clip(tt/.30,0,1);q=q*q*(3-2*q)
 overlap=(-.55*np.exp(-(s/.16)**2)+.20*np.exp(-((1-s)/.16)**2))
 z+=q[:,None]*overlap[None,:]
 # Named contact continuations are posed beneath the adjacent whole petal;
 # the broad right crown/outside face stays intact away from its side end.
 # This is explicit local overlap ownership, not a crop/size filter/back pad.
 if j in [1,4]:
  under=(1.15 if j==1 else .85)*np.exp(-((1-s)/.16)**2)
  z-=q[:,None]*under[None,:]
 points=np.concatenate([xy,z[:,:,None]],axis=2);n,m=points.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c,d=[q.ravel() for q in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c],np.c_[a,c,d]])
 mesh=tm.Trimesh(points.reshape(-1,3),ff,process=False)
 if np.median(mesh.face_normals[:,2])<0:mesh.invert()
 np.savez_compressed(OUT/f'{name}-authored-middle.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/f'{name}-open-middle.ply');meshes.append(tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False))
 records.append({'id':name,'outer_source_arc_px':arc.tolist(),'root_source_px':roots[j],'crest_z_mm':crest_z[j],'right_crest_source_px':cp.tolist() if j==1 else None,'root_and_hidden_ownership_inferred':True})
cap=tm.load(ROOT/'build/botanical-carved-centres-v4-2026-11-23/flower-1-seedhead.stl');meshes.append(cap)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V35 base whole-face return / locally tucked joins · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN new whole-petal interpretation, no inherited acceptance/print','source_boundary_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'proposal':'Five complete folded fans with distinct inferred roots/overlaps, broad outside faces and returned continuations, not old partial face masks. Petal ownership/count/Z authored. No historical authentication.','surfaces':records,'longitudinal_stations':stations,'closed':False,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
