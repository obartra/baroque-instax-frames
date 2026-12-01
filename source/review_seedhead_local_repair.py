"""Retain the repaired outer cap, fill only an enclosed negative micro-cavity.

This is an explicitly new candidate, not an unchanged triangle certificate.
The rejected parent, all removed internal triangles and comparisons remain.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-seedhead-local-repair-solid-trial-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-seedhead-local-intersection-trial-2026-11-23/cap-exact-solid.npz';d=np.load(p);raw=tm.Trimesh(d['vertices'],d['faces'],process=False);parts=raw.split(only_watertight=False);positive=[m for m in parts if m.volume>0];negative=[m for m in parts if m.volume<0];assert len(positive)==1 and len(negative)==1
mesh=positive[0];cavity=negative[0];contained=mesh.contains(cavity.vertices);assert np.all(contained),'Do not fill a boundary open to exterior';assert abs(cavity.volume)<.0001
np.savez_compressed(OUT/'removed-enclosed-negative-cavity.npz',vertices=cavity.vertices,faces=cavity.faces)
np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'cap-local-repair-solid-trial.stl')
oldp=ROOT/'build/botanical-FUL-edge-turns-v49-2026-11-23/cap-exact-solid.npz';olddata=np.load(oldp);old=tm.Trimesh(olddata['vertices'],olddata['faces'],process=False)
lo=np.minimum(old.bounds[0],mesh.bounds[0]);hi=np.maximum(old.bounds[1],mesh.bounds[1]);limits=(lo,hi)
fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=170)
for ax,(m,title,e,a) in zip(axs.flat,[(old,'old front',90,-90),(mesh,'repaired front',90,-90),(mesh,'repaired left',25,-120),(old,'old low',5,-90),(mesh,'repaired low',5,-90),(mesh,'repaired right',25,-60)]):render(ax,[(m,np.array([.60]*3))],e,a,width=1100,limits=None);ax.set_title(title)
fig.suptitle('Original carving / local boundary repair · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-comparison.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new local numerical repair candidate; exactcrossings/export/shape/source review required','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'One positive outer cap from local intersection CutAndFill trial retained exactly. One negative40face microcavity filled after all cavity vertices ray-classified within positiveouter, absvolume<.0001mm3. No exterior islands or carving faces removed, no largestcomponent rule, every removed cavity face archived. Source targetcap is a solid carved seedhead, no internal cavity specified. Robust containment/crossing verification independent still required.','filled_enclosed_cavity_mm3':float(abs(cavity.volume)),'filled_cavity_bounds_mm':cavity.bounds.tolist(),'all_cavity_vertices_reported_inside_outer':bool(contained.all()),'actual_positive_outer_geometry_changed_from_parent':False,'source_outer_geometry_pre_localrepair_not_unchanged':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
