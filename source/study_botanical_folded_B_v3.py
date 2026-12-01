"""Source-owned, unequally folded B gathering: open author study.

Whole laminae are proposals, not unions/extrusions of visible-face masks.
Two visible flows share a root and become unequal hood/fan bodies. Concealed
continuations and cross-sections are explicitly authored, not measured depth.
"""
import json,hashlib,sys
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
SOLID='--solid' in sys.argv
OUT=ROOT/f"build/botanical-M1-B-folded-v3{'-solid' if SOLID else '-surface'}-2026-11-23";OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-M1-rear-acanthus-2026-11-23/frozen-M1-whole-visible-body-proposals.json';raw=P.read_bytes()
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
units=[dict(id='upper-hood',
 center=[[113,307],[105,288],[103,270],[102,251],[104,234],[104,217],[98,201],[89,188],[77,181],[67,184],[63,190],[67,195]],
 left=[[107,311],[98,299],[88,288],[93,267],[98,248],[95,222],[80,210],[68,203],[61,200],[58,194],[61,200],[66,196]],
 right=[[121,308],[110,289],[107,278],[109,254],[114,241],[121,230],[126,220],[117,193],[103,175],[85,168],[65,173],[68,194]],
 z=[4.3,4.65,5.0,5.3,5.7,6.3,7.1,7.7,7.9,7.5,6.7,6.5],
 edgeL=[0,-.1,-.1,-.1,-.1,0,.1,-.1,-.1,.1,.1,0],
 edgeR=[0,-.1,-.1,-.15,-.3,-.5,-.6,-.3,0,.1,.05,0],
 scoop=[0,.1,.25,.5,.8,1,1.1,1,.65,.25,.05,0]),
 dict(id='forward-fan',
 center=[[113,307],[105,288],[100,272],[88,258],[70,253],[53,256],[44,266],[48,281],[58,294]],
 left=[[107,311],[98,299],[89,294],[79,290],[69,292],[58,294],[45,304],[33,293],[57,295]],
 right=[[121,308],[110,289],[107,278],[107,266],[90,240],[60,232],[35,245],[28,266],[60,291]],
 z=[4.3,4.65,5.1,5.7,6.5,7.3,7.6,7.0,6.1],
 edgeL=[0,-.1,-.2,-.3,-.4,-.3,.1,.15,0],
 edgeR=[0,-.1,-.2,-.5,-.6,-.3,.1,0,0],
 scoop=[0,.1,.2,.5,.7,.85,.70,.35,0])]
units=units[:1] if '--hood-only' in sys.argv else units
meshes=[];records=[]
for u in units:
 c=np.array(u['center'],float);l=np.array(u['left'],float);r=np.array(u['right'],float)
 k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];k/=k[-1];t=np.linspace(0,1,260);s=np.linspace(-1,1,111)[None,:]
 interp=lambda p:CubicSpline(k,world(p),axis=0,bc_type='natural')(t)
 cc=interp(c);ll=interp(l);rr=interp(r)
 xy=cc[:,None,:]+np.where((s<0)[:,:,None],(cc-ll)[:,None,:]*s[:,:,None],(rr-cc)[:,None,:]*s[:,:,None])
 z=PchipInterpolator(k,u['z'])(t)[:,None]+np.where(s<0,PchipInterpolator(k,u['edgeL'])(t)[:,None]*abs(s)**1.5,PchipInterpolator(k,u['edgeR'])(t)[:,None]*abs(s)**1.5)
 z-=PchipInterpolator(k,u['scoop'])(t)[:,None]*np.sin(np.pi*np.clip(s,0,1))**1.5
 v=np.concatenate([xy,z[:,:,None]],axis=2);n,m=v.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c0,d=[x.ravel() for x in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c0],np.c_[a,c0,d]]);mesh=tm.Trimesh(v.reshape(-1,3),ff,process=False)
 if np.median(mesh.face_normals[:,2])<0:mesh.invert()
 np.savez_compressed(OUT/f"{u['id']}-middle.npz",vertices=mesh.vertices,faces=mesh.faces)
 if SOLID:
  from thicken_carved_surface import distance_skin
  from remove_false_bottom_rails import manifold,native
  mesh,notes=distance_skin(mesh,.60,pitch=.055,surface_step=.05);np.savez_compressed(OUT/f"{u['id']}-raw-solid.npz",vertices=mesh.vertices,faces=mesh.faces);mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/f"{u['id']}-final-solid.npz",vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/f"{u['id']}.stl")
 else:
  notes={'status':'Open zero-thickness two-sided actual surface'};mesh=tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False)
 meshes.append(mesh);records.append(dict(u,closure=notes))
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('M1-B whole folded gathering · actual artist study, UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole folded gathering study','source_sha256':hashlib.sha256(raw).hexdigest(),'authored_unequal_laminae':records,'source_paths_and_domains_not_full_hidden_organ_authority':True,'hidden_sections_inferred':True,'printed':False},indent=2)+'\n')
(OUT/'generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
