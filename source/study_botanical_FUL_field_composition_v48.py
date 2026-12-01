"""Actual whole flower composed from the reposed relief and valid seedhead.

Unapproved source-informed miniature carving study; this is not an accepted
master or a visually unchanged conversion. Exact surfaces and transforms kept.
"""
import json,hashlib,shutil
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-field-composition-v48-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-tapered-carving-v47-2026-11-23/exact-solid.npz';d=np.load(p);body=tm.Trimesh(d['vertices'],d['faces'],process=False);shutil.copyfile(p,OUT/'body-exact-solid.npz')
c=ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl';cap=tm.load(c,process=True);cap.apply_translation([0,0,.8]);np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=cap.vertices,faces=cap.faces);cap.export(OUT/'cap-artist-control.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(body,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V48 source-specific carving / reposed broad bodies · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new whole flower visible composition; not connectedness/mfg or historical approval','inputs':[{'path':str(q.relative_to(ROOT)),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in [p,c]],'body_pose':'Existing source-specific fine relief retained; explicit whole lower body macro reduced relative5mm by.55; broad full-flower low frequency depth scaled.62 about1.3mm then raised1.5mm. All these are new miniature-carving choices requiring comparison, no source-depth truth.','closure':'Whole paired vertical reverse .24mm margin to .60body within.55mm; full2xsubdivision then edge rounding40steps lambda.28 with front interior beyond.12mm/back interior beyond1mm pinned. No sampled-neighbour envelope in actual finalbody. No normal minimum/toolpath/fit certificate.','cap_transform_mm':[0,0,.8],'cap_source_export_valid_but_new_export_not_yet_audited':True,'body_and_cap_union_not_yet_done':True,'source_silhouette_and_medium_carving_need_fresh_review':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
