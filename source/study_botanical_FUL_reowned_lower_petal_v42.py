"""Reassign complete lower-left fan margin to its internal returned edge.

The whole-flower source silhouette is not treated as each petal's boundary.
Neighbouring lower blade retains the complete outside lower lobe; this fan
owns a curved internal edge/face and inferred hidden root. New interpretation.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
B=ROOT/'build/botanical-FUL-contact-joins-v35-surface-2026-11-23';OUT=ROOT/'build/botanical-FUL-reowned-lower-petal-v42-surface-2026-11-23';OUT.mkdir(exist_ok=True)
r=json.loads((ROOT/'build/volumetric-botanical-v19-2026-11-22/source-flower-boundaries.json').read_text());sourceedge=np.array(r['flowers'][0]['outline_px']);f=.0944206008583691;world=lambda a:np.stack([(a[...,0]-627)*f,(628-a[...,1])*f],axis=-1)
meshes=[];records=[]
for p in sorted(B.glob('*-authored-middle.npz')):
 d=np.load(p);v=d['vertices'].copy().reshape(150,200,3);ff=d['faces'];old=v.copy()
 if p.name.startswith('left-lower-fan'):
  arc=np.vstack([[[201,307],[201,324],[204,341],[203,348],[198,355],[192,363],[191,374],[178,373]],sourceedge[49:64]])
  cp=arc.copy();direction=np.array([201,280])-arc;direction/=np.linalg.norm(direction,axis=1,keepdims=True);cp+=direction*(.30/f)
  cp[:8]=[[201,307],[201,323],[203,339],[202,346],[198,348],[191,352],[184,356],[178,362]]
  k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))];k/=k[-1];s=np.linspace(0,1,200);t=np.linspace(0,1,150);outer=world(CubicSpline(k,arc,bc_type='natural')(s));crest=world(CubicSpline(k,cp,bc_type='natural')(s));root=world(np.array([201,280]));direction=outer-root;direction/=np.linalg.norm(direction,axis=1,keepdims=True);inner=root+direction*1.05
  returned=outer+.25*(crest-outer);xy=CubicSpline([0,.3,.62,.78,.91,1],np.stack([inner,inner+.3*(crest-inner),inner+.8*(crest-inner),crest,outer,returned]),axis=0,bc_type='natural')(t)
  cz=PchipInterpolator(k,np.r_[[4.9,5.6,6.8,7.4,7.45,7.35,7.05,6.9],np.linspace(6.8,6.6,len(arc)-8)])(s);span=np.linalg.norm(crest-outer,axis=1);depth=.30+.85*np.minimum(span/1.8,1)
  zr=np.stack([np.full(200,4.5),np.full(200,4.65),cz-.85,cz,cz-depth,cz-depth-.3]);z=CubicSpline([0,.3,.62,.78,.91,1],zr,axis=0,bc_type='natural')(t);v=np.concatenate([xy,z[:,:,None]],axis=2)
 np.savez_compressed(OUT/p.name,vertices=v.reshape(-1,3),faces=ff);m=tm.Trimesh(v.reshape(-1,3),ff,process=False);m.export(OUT/p.name.replace('-authored-middle.npz','-open-middle.ply'));meshes.append(tm.Trimesh(m.vertices,np.vstack([ff,ff[:,::-1]]),process=False));records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'new_whole_parameterization':p.name.startswith('left-lower-fan')})
cap=tm.load(ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl');meshes.append(cap)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V42 curved internal-margin lower petal · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN UNAPPROVED new lower petal whole-body ownership','inputs':records,'new_lower_outer_arc_px':arc.tolist(),'new_lower_crest_px':cp.tolist(),'note':'Internal side edge/return belongs to whole lower-left fan; old lower petal remains entire including outside lower lobe. Complete union silhouette/roots/contacts and anatomy require actual review. All depths and hidden interpretation are authored.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
