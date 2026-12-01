"""Constant-thinner artist closure control. Frozen V21 middle unchanged.

No claim of calibrated physical walls or print readiness. This tests whether
closure thickness is manufacturing a constant bead at otherwise varied margins.
"""
import json,hashlib,sys,io
import numpy as np,trimesh as tm
from paths import ROOT
from thicken_carved_surface import distance_skin
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
which=int(sys.argv[1]);thickness=float(sys.argv[2]) if len(sys.argv)>2 else .34
OUT=ROOT/'build/botanical-principal-skin-v22-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/f'build/botanical-principal-turns-v21-2026-11-23/flower-{which}-authored-middle.npz';raw=p.read_bytes();d=np.load(p);surface=tm.Trimesh(d['vertices'],d['faces'],process=False)
mesh,notes=distance_skin(surface,thickness,pitch=.055,surface_step=.045);np.savez_compressed(OUT/f'flower-{which}-raw-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/f'flower-{which}-final-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
serialized=mesh.export(file_type='stl');check=tm.load(io.BytesIO(serialized),file_type='stl',process=False);uv,inv=np.unique(check.vertices,axis=0,return_inverse=True);check=tm.Trimesh(uv,inv[check.faces],process=False);assert check.is_volume and not np.count_nonzero(check.area_faces==0);(OUT/f'flower-{which}-continuous-corolla.stl').write_bytes(serialized)
cap=tm.load(ROOT/f'build/botanical-carved-centres-v4-2026-11-23/flower-{which}-seedhead.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle(f'Principal{which} · frozen V21 middle + {thickness}mm artist skin · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{which}-actual-views.png');plt.close(fig)
(OUT/f'flower-{which}-study.json').write_text(json.dumps({'status':'UNAPPROVED artistic closure-thickness control only','frozen_middle':str(p),'middle_sha256':hashlib.sha256(raw).hexdigest(),'middle_changed':False,'closure':notes,'index_float32_volume':bool(check.is_volume),'exact_float32_zero_area':int(np.count_nonzero(check.area_faces==0)),'thickness_not_calibrated_or_minimum_certificate':True,'no_art_or_root_approval_inherited':True,'printed':False},indent=2)+'\n');(OUT/f'flower-{which}-generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
