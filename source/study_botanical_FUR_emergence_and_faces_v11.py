"""AUTHOR new whole flower emergence/face hierarchy, not an approved repair."""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-FUR-emergence-faces-v11-2026-11-23';O.mkdir(exist_ok=True)
B=ROOT/'quality/author-FUR-crowded-whole-grains-a8-2026-11-23/frozen-build'
M=ROOT/'quality/author-FUR-medium-face-continuation-a10-2026-11-23/frozen-build'
P=B/'FUR-body-root-continuation-exact.npz';C=B/'FUR-centre-exact-solid.npz'
R=B/'body-operation-data.npz';D=M/'body-medium-operation-data.npz'
d=np.load(P);cap=np.load(C);root=np.load(R);med=np.load(D);v=d['vertices'].copy();cv=cap['vertices'].copy()
# Lower the whole original gathering rather than leaving a tall supporting
# body shoulder exposed below it. Grain bodies translate rigidly intact.
# The same previous anatomical root support controls body emergence; this
# is new visible pose, not a calibrated fit or automatic collar fix.
root_delta=np.zeros(len(v));root_delta[root['changed_ids']]=-.60*root['blend']
gains={'UR-WHOLE-RETURNED-FACE':3.1,'LL-WHOLE-CANTED-FACE':2.7,'LOW-WHOLE-LEFT-FACE':2.4,'LOW-WHOLE-RIGHT-FACE':2.2}
medium_delta=np.zeros(len(v))
for name,gain in gains.items():medium_delta[med[name+'_changed_ids']]+=gain*med[name+'_delta']
delta=root_delta+medium_delta;v[:,2]+=delta;cv[:,2]-=.60
body=tm.Trimesh(v,d['faces'],process=False);centre=tm.Trimesh(cv,cap['faces'],process=False)
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=d['faces']);np.savez_compressed(O/'centre-exact-solid.npz',vertices=cv,faces=cap['faces'])
np.savez_compressed(O/'whole-operation.npz',root_delta_z=root_delta,medium_delta_z=medium_delta,total_delta_z=delta,centre_rigid_translation_mm=np.array([0,0,-.60]))
body.export(O/'FUR-body-v11.stl');centre.export(O/'FUR-centre-v11.stl')
for mode in ['neutral','ownership']:
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
 for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
  colors=([.6]*3,[.6]*3)if mode=='neutral'else([.35,.58,.74],[.76,.57,.31]);render(ax,[(body,np.array(colors[0])),(centre,np.array(colors[1]))],e,a,width=1100,light_direction=l);ax.set_title(title)
 fig.suptitle('FUR11 whole emergence/complete face hierarchy · UNAPPROVED');fig.tight_layout();fig.savefig(O/(mode+'-actual-views.png'));plt.close(fig)
meta={'status':'UNAPPROVED root-author new whole body/centre visible pose, no inherited approval','construction':'Existing A8 wholegrain bodies rigid−.60mm, bodyrootuses sameoldlobedquintic anatomicalsupport but−.60*oldblend to reduce visible supporting shoulder. Grainformnotflattened/cropped. Complete broadA10fourface crosssection gains independentlyreposed3.1/2.7/2.4/2.2; all bodybranches share same XYdeltaZ, no narrowcrease/noisefill/newpads. FullCrows/reverses sidepositions new; actualroot/secondaryhierarchy/wholeart/normalwalls/embedding/serialization must be re-reviewed. ExistinginvalidcentreSTLprecision notfixedhere.','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,C,R,D]],'new_medium_gains':gains,'new_gathering_pose_z_mm':-.60,'source_Z':'unknown; these are artist wholeface/attachment poses, not source-recovered geometry or printability prescriptions','printed':False}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('FUR11',delta.min(),delta.max(),flush=True)
