"""Wholebody relief pose anchored to rear ground instead of rigid downwardshift."""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-LU-ground-posed-v26-2026-11-23';out.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-nested-lines-v25-2026-11-23/body-exact-solid.npz';d=np.load(p);v=d['vertices'].copy();v[:,2]=.68+.75*(v[:,2]-.68);m=tm.Trimesh(v,d['faces'],process=False);np.savez_compressed(out/'body-exact-solid.npz',vertices=v,faces=d['faces']);m.export(out/'LU-ground-posed-v26.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Ground-anchored whole LU pose · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED changedwholebodydepthpose; allsculptural/manufacturing/physicalreviewfresh','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Complete LU25 geometry transformed by Z=.68+.75*(Z-.68), XY/facesunchanged. Source-independent artist relief-depthpose, NOT previous rigid−1.5mmshift which moved lowbody belowcurrentground/bed. Highpeakstayssimilarwhilewholelowreturnsremainaboveexistingrearplane. Allfolddepths/lines/skinschange; no inheritedbody/fine/normalwallapproval. Contactcontinuationsstillseparateauthoringproblem.','bounds_mm':m.bounds.tolist(),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
