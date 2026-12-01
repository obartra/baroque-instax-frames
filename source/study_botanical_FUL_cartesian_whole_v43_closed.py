"""New closed whole artist control with authored Cartesian lower complex, not a slicer/manufacturing certificate."""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from thicken_carved_surface import distance_skin
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
B=ROOT/'build/botanical-FUL-contact-joins-v35-surface-2026-11-23'
OUT=ROOT/'build/botanical-FUL-cartesian-whole-v43-closed-control-2026-11-23';OUT.mkdir(exist_ok=True)
surfaces=[];records=[]
paths=[B/f'{name}-authored-middle.npz' for name in ['upper-broad-petal','right-broad-returned-petal','left-upper-petal']]+[ROOT/'build/botanical-FUL-whole-lower-cartesian-a4-2026-11-23/whole-lower-authored-surface.npz']
for p in paths:
 d=np.load(p);surfaces.append(tm.Trimesh(d['vertices'],d['faces'],process=False));records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
raw=tm.util.concatenate(surfaces)
mesh,notes=distance_skin(raw,.56,pitch=.075,surface_step=.065)
np.savez_compressed(OUT/'raw-exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUL-closed-artist-control.stl')
cap=tm.load(ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V43 whole lower Cartesian complex · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED CLOSED ARTIST CONTROL, NOT print-ready','inputs':records,'closure':notes,'purpose':'Assess actual volume, underlap/junctions and new lower return. Closed distance union changes lips/gaps/silhouette and requires fresh artistic comparison; it cannot inherit open-surface findings.','nominal_skin_is_not_global_minimum_or_toolpath_certificate':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
