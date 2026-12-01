"""Correct explicit V50 side-strip winding only; keep every vertex/front/back."""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-FUL-triangle-back-v51-2026-11-23';out.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-triangle-back-v50-2026-11-23/body-exact-solid.npz';d=np.load(p);v=d['vertices'];f=d['faces'].copy();n=int(d['immutable_front_face_count']);f[2*n:]=f[2*n:,::-1]
m=tm.Trimesh(v,f,process=False);assert m.is_watertight and m.is_winding_consistent and m.is_volume
np.savez_compressed(out/'body-exact-solid.npz',vertices=v,faces=f,immutable_front_face_count=n);m.export(out/'FUL-immutable-front-triangle-back-v51.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Exact FUL49 front / corrected V51 edge winding · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED reverse and edge require actual geometry/thickness/art review','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'operation':'Only reverse winding of V50 side-strip faces; all vertex positions, every front and reverse triangle unchanged. Correct inconsistent inward side normals. No normal-minimum guarantee is inferred.','topology_closed':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'is_volume':bool(m.is_volume),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
