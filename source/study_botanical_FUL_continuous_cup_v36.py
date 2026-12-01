"""Whole continuous ruffled corolla artist proposal, not proved petal count.

Source-projected whole outline and internal crowns, explicitly inferred Z,
roots and return sections. No cut petal sides, added backing or clipped lobes.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-continuous-cup-v36-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/volumetric-botanical-v19-2026-11-22/source-flower-boundaries.json';r=json.loads(p.read_text());arc=np.array(r['flowers'][0]['outline_px'],float);f=.0944206008583691
world=lambda p:np.stack([(p[...,0]-627)*f,(628-p[...,1])*f],axis=-1)
root=world(np.array([201,280]));k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))];k/=k[-1];s=np.linspace(0,1,600,endpoint=False);t=np.linspace(0,1,160)
outer=world(CubicSpline(k,arc,bc_type='periodic')(s));d=np.array([201,280])-arc;d/=np.linalg.norm(d,axis=1,keepdims=True);cp=arc+d*(.55/f)
cp[30:37]=[[300,333],[296,340],[283,324],[277,324],[266,328],[254,331],[242,334]]
cp[44:51]=[[200,380],[195,368],[194,355],[189,351],[182,354],[174,360],[162,362]]
cp[-1]=cp[0];crest=world(CubicSpline(k,cp,bc_type='periodic')(s))
# Broad unequal section heights: artist depth, no luminance-to-height claim.
iz=np.array([0,3,7,10,12,16,22,27,30,33,36,39,43,46,48,52,58,63,68,74,78,82,84]);zz=np.array([7,7.8,8.1,7.4,6.8,7.1,6.9,7.0,6.8,7.15,6.7,6.5,6.25,7.0,7.15,6.8,6.6,6.2,6.9,7.0,6.6,6.8,7])
cz=CubicSpline(k[iz],zz,bc_type='periodic')(s)
span=np.linalg.norm(crest-outer,axis=1);depth=.22+.95*np.minimum(span/2.2,1)**1.2
inner=root+(outer-root)/np.linalg.norm(outer-root,axis=1,keepdims=True)*1.05
returned=outer+.25*(crest-outer)
xyrows=np.stack([inner,inner+.30*(crest-inner),inner+.78*(crest-inner),crest,outer,returned]);zrows=np.stack([np.full(len(s),4.35),np.full(len(s),4.55),cz-1.0,cz,cz-depth,cz-depth-.25])
xy=CubicSpline([0,.3,.62,.78,.91,1],xyrows,axis=0,bc_type='natural')(t);z=CubicSpline([0,.3,.62,.78,.91,1],zrows,axis=0,bc_type='natural')(t)
v=np.concatenate([xy,z[:,:,None]],axis=2);ids=np.arange(len(t)*len(s)).reshape(len(t),len(s));a=ids[:-1].ravel();b=ids[1:].ravel();c=np.roll(ids[1:],-1,axis=1).ravel();d=np.roll(ids[:-1],-1,axis=1).ravel();ff=np.vstack([np.c_[a,b,c],np.c_[a,c,d]]);mesh=tm.Trimesh(v.reshape(-1,3),ff,process=False)
if np.median(mesh.face_normals[:,2])<0:mesh.invert()
np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUL-open-middle.ply');display=tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False);cap=tm.load(ROOT/'build/botanical-carved-centres-v4-2026-11-23/flower-1-seedhead.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V36 continuous ruffled cup · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN UNAPPROVED new whole continuous-cup interpretation','source_boundary_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'crest_source_px':cp.tolist(),'depth_z_and_hidden_roots_inferred':True,'no_independent_complete_petals_claim':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
