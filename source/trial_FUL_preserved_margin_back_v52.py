"""Retain complete FUL49 face/edge anatomy; deepen only reverse interior.
This revises the back without adding V51's straight edge curtain.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-FUL-preserved-margin-back-v52-2026-11-23';out.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-edge-turns-v49-2026-11-23/body-exact-solid.npz';masks=ROOT/'quality/manufacturing-FUL-field-composition-v48-2026-11-23/V49-native-face-classification.npz';gp=ROOT/'build/botanical-FUL-triangle-back-v50-2026-11-23/reverse-envelope-grid.npz';cp=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json'
d=np.load(p);a=np.load(masks);g=np.load(gp);v=d['vertices'].copy();ff=d['faces'];edge=np.asarray(json.loads(cp.read_text())['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f]);ids=a['reverse_native_vertex_ids'];dist=shapely.distance(shapely.points(v[ids,:2]),poly.boundary)
lower=RegularGridInterpolator((g['ys'],g['xs']),g['lower_z_mm'])(v[ids][:,[1,0]]);assert np.isfinite(lower).all();weight=np.clip((dist-.55)/1.,0,1);weight=weight*weight*(3-2*weight);v[ids,2]-=weight*np.maximum(v[ids,2]-lower,0)
front_ids=a['front_native_vertex_ids'];side_ids=np.unique(ff[a['rounded_original_side_band']]);assert np.array_equal(v[front_ids],d['vertices'][front_ids]);assert np.array_equal(v[side_ids],d['vertices'][side_ids]);m=tm.Trimesh(v,ff,process=False);assert m.is_watertight and m.is_winding_consistent and m.is_volume
np.savez_compressed(out/'body-exact-solid.npz',vertices=v,faces=ff);m.export(out/'FUL-preserved-margin-back-v52.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Exact FUL49 front and rounded edge / new interior back · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED new reverse interior; geometry/thickness/art/print review pending','inputs':[{'path':str(q.relative_to(ROOT)),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in [p,masks,gp,cp]],'construction':'All FUL49 vertices, faces and winding retained except reverse-native interior Z. Original complete roundedside and every front vertex bitwise unchanged. Reverse beyond.55mm sourceboundary distance transitions over1mm to lower analytictriangle-envelope gridfromV50. Back only deepens, no XYgrowth, no new straight sidecurtain. Original fine taperedmargin retained; no claim it satisfies a global normalminimum. Envelopegrid interpolation/trianglecoverage and all thickness/underturn/support toolpaths require independent review.','all_front_positions_bitwise_unchanged':True,'all_original_rounded_side_positions_bitwise_unchanged':True,'changed_vertex_count':int(np.any(v!=d['vertices'],axis=1).sum()),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
