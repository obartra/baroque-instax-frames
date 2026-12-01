"""Complete a sculpted petal back without a silhouette plate or new front cap.

Actual lower triangles of individually authored wrapping petals constrain the
front of this new back. The hidden transverse back remains an artist proposal.
No body brightness or pixel heights are sampled.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-wrapped-back-completion-v5-2026-11-23';OUT.mkdir(exist_ok=True)
PARTS=ROOT/'build/botanical-wrapped-companion-v3-2026-11-23';P=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json';raw=P.read_bytes();organ=next(o for o in json.loads(raw)['organs'] if o['id']=='BLR');(OUT/'source-contract.json').write_bytes(raw)
factor=.0944206008583691
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*factor,(628-p[:,1])*factor]
# Root/body construction consists solely of original independently posed petal
# volumes and their existing anatomical root gather, without an added shared bowl.
parts=[];hashes={}
for p in sorted(PARTS.glob('BLR-P*-wrap.stl')):
 parts.append(tm.load(p));hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
missing=np.array([],bool)
for p in sorted(PARTS.glob('BLR-interior-grain-*.stl')):parts.append(tm.load(p));hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['BLR-proposed-calyx.stl','BLR-internal-petal-root-gather.stl','BLR-proposed-local-root.stl']:
 p=PARTS/name;parts.append(tm.load(p));hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
tm.util.concatenate(parts).export(OUT/'BLR-raw-assembly.ply')
# Render the actual solid union as well: concatenated intersecting skins cause
# misleading coincident contact fringes. This does not certify source anatomy.
import manifold3d as md
from remove_false_bottom_rails import manifold,native
solid=md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add);assert solid.status()==md.Error.NoError
union=native(solid);np.savez_compressed(OUT/'BLR-raw-solid.npz',vertices=union.vertices,faces=union.faces)
union=native(solid.simplify(.00001));np.savez_compressed(OUT/'BLR-final-solid.npz',vertices=union.vertices,faces=union.faces)
import io
serialized=union.export(file_type='stl');check=tm.load(io.BytesIO(serialized),file_type='stl',process=False);uv,inv=np.unique(check.vertices,axis=0,return_inverse=True);check=tm.Trimesh(uv,inv[check.faces],process=False)
print('EXACT FLOAT32',check.is_watertight,check.is_volume,int(np.count_nonzero(check.area_faces==0)),flush=True)
assert check.is_volume and not np.count_nonzero(check.area_faces==0)
(OUT/'BLR-union.stl').write_bytes(serialized);parts=[union]
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BLR exact petal-volume union · no shared rear bowl · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED actual-petal back completion experiment','source_sha256':hashlib.sha256(raw).hexdigest(),'petal_inputs_sha256':hashes,'front_constraint':'Existing source-specific seven wrap volumes unchanged; actual boolean union, no shared back body.','rear_proposal':'No added rear body retained; existing independently closed .58mm petal volumes and existing anatomical roots only. Hidden source anatomy uncertain.','nearest_fallback_xy_count':int(missing.sum()),'hidden_rear_not_observed':True,'printed':False,'open_issues':['Source anatomy and new body/front occlusion require review','Actual union/connection not yet certified','Overhang/feature calibration and installed FLR/root pending']},indent=2)+'\n')
