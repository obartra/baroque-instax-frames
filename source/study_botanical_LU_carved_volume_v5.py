"""LU carved-volume control: finite 3D body, not a paired vertical sheet.

The V3 front is a density/anatomy starting control, not an approved carving.
This new normal-anchored distance body tests ordinary views. Offsets/closure
can change details and margins and require independent source comparison.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from thicken_carved_surface import distance_skin
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-carved-volume-v5-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-faired-margins-v3-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);top=tm.Trimesh(d['vertices'],d['faces'],process=False)
if np.median(top.face_normals[:,2])<0:top.invert()
normal=top.vertex_normals
middle=tm.Trimesh(top.vertices-.45*normal,top.faces,process=False)
np.savez_compressed(OUT/'authored-middle.npz',vertices=middle.vertices,faces=middle.faces)
mesh,notes=distance_skin(middle,.9,pitch=.075,surface_step=.065)
np.savez_compressed(OUT/'raw-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'LU-carved-volume.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V5 normal-anchored carved-volume control · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED actual closed carved-volume artist study','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'V3 field-assisted surface offset -.45mm along area-derived vertex normal, then .90mm nominal distance neighbourhood, pitch .075mm/sample .065. This is NEW geometry: not an exact preserved native top, universal normal minimum, calibrated fine detail or approved source transfer.','closure':notes,'no_mechanics_or_frame_installation':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
