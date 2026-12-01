"""Reconstruct a thin seedhead basal skirt, retaining the upper carving.

New visible geometry must be re-reviewed. This is not exact triangle cleanup,
nor a claim that manifoldness proves absence of self-intersection.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-seedhead-basal-seat-trial-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-edge-turns-v49-2026-11-23/cap-exact-solid.npz';d=np.load(p);old=tm.Trimesh(d['vertices'],d['faces'],process=False)
z=float(old.bounds[0,2]+.05)
new=tm.intersections.slice_mesh_plane(old,[0,0,1],[0,0,z],cap=True,engine='triangle')
np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=new.vertices,faces=new.faces);new.export(OUT/'cap-basal-seat-trial.stl')
fig,axs=plt.subplots(2,3,figsize=(12,8),dpi=160)
for ax,(mesh,title,e,a) in zip(axs.flat,[(old,'old front',90,-90),(new,'new front',90,-90),(new,'new oblique',20,-120),(old,'old low',2,-90),(new,'new low',2,-90),(new,'new reverse',-45,-70)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=800);ax.set_title(title)
fig.suptitle('Seedhead lower skirt reconstruction trial · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-comparison.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new basal reconstruction, not a no-crossing certificate','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Exact cap above horizontal minZ+.05mm retained, crossing-prone low basal skirt removed and section triangulated as a new flat attachment underside. Not source-proven hidden form. All upper unchanged faces/positions except triangles intersecting cut; fullcap crossing inspection still required.','plane_z_mm':z,'old_min_z_mm':float(old.bounds[0,2]),'old_volume_mm3':float(old.volume),'new_volume_mm3':float(new.volume),'new_closed':bool(new.is_watertight),'new_euler':int(new.euler_number),'new_degenerate_faces':int((new.area_faces==0).sum()),'upper_carving_and_new_basal_silhouette_need_actual_review':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
