"""Exact chain-preserving cancellation of one reversed coplanar fold.
No position changes; an explicitly new boundary requiring independent review.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-seedhead-coplanar-patch-v2-2026-11-23';out.mkdir(exist_ok=True)
p=ROOT/'build/botanical-seedhead-local-repair-solid-trial-2026-11-23/cap-exact-solid.npz';d=np.load(p);v=d['vertices'];f=d['faces'].copy()
assert np.array_equal(f[132283],[0,11,7]);assert np.array_equal(f[132302],[0,7,20])
old=f[[132283,132302]].copy();f[132283]=[0,11,20];f[132302]=[20,11,7]
np.savez_compressed(out/'archived-replaced-faces.npz',vertices=v,faces=old,face_ids=[132283,132302])
np.savez_compressed(out/'cap-exact-solid.npz',vertices=v,faces=f)
m=tm.Trimesh(v,f,process=False);m.export(out/'cap-coplanar-patch-v2.stl')
assert m.is_watertight and m.is_winding_consistent and m.euler_number==2
fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=160)
for ax,(title,e,a) in zip(axs.flat,[('front',90,-90),('left',25,-120),('right',25,-60),('low',5,-90),('under',-30,-65),('reverse',-90,-90)]):
 render(ax,[(m,np.array([.6]*3))],e,a,width=1000);ax.set_title(title)
fig.suptitle('New local boundary patch · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED exact new boundary; independent geometry and sculpture review required','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'operation':'Replace exactly two opposite coplanar overlapping triangles [0,11,7] / [0,7,20] with [0,11,20] / [20,11,7]. Same oriented external boundary, no vertex moved; fill and original local repair remain new geometry. No other face changes.','all_vertex_positions_unchanged':True,'topology_closed':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
