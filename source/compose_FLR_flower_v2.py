"""Whole source-specific corolla with explicitly adapted new repaired centre."""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-FLR-whole-flower-v2-2026-11-23';out.mkdir(exist_ok=True)
bp=ROOT/'build/botanical-FLR-whole-carving-v1-2026-11-23/body-exact-solid.npz';cp=ROOT/'build/botanical-seedhead-coplanar-patch-v2-2026-11-23/cap-exact-solid.npz'
b=np.load(bp);c=np.load(cp);v=c['vertices'].copy();oldlo=v.min(0);oldhi=v.max(0)
# Observed target centre footprint is from frozen source trace, not hidden Z.
f=.0944206008583691;xylo=np.array([(1081-627)*f,(628-877)*f]);xyhi=np.array([(1155-627)*f,(628-817)*f]);v[:,:2]=xylo+(v[:,:2]-oldlo[:2])/(oldhi[:2]-oldlo[:2])*(xyhi-xylo);v[:,2]=4.4+.75*(v[:,2]-oldlo[2])
np.savez_compressed(out/'body-exact-solid.npz',vertices=b['vertices'],faces=b['faces']);np.savez_compressed(out/'cap-exact-solid.npz',vertices=v,faces=c['faces'])
items=[(tm.Trimesh(b['vertices'],b['faces'],process=False),np.array([.6]*3)),(tm.Trimesh(v,c['faces'],process=False),np.array([.6]*3))]
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,items,e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Complete lower-right flower · new unjoined study · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED complete whole art study, unjoined body and centre; source/root/solid/print checks pending','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [bp,cp]],'construction':'Exact complete FLR corolla v1 retained. New local-repaired cap v2 affinely adapted to source traced centre envelope1081..1155x817..877px, own dome height.75 of parent and baseZ4.4mm. Reuse of carved seedhead family is an explicit miniature adaptation, not claimed recovered source anatomy. No petal masks, XY crops or added external bead. Root intersection and whole shape require independent review.','printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
