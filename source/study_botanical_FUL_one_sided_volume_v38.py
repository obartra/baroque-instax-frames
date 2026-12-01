"""One-sided carved-body control with fixed front and complete visible XY.

Unlike V5's spherical front/border outgrowth, only the underside changes.
Sampled lower distance envelope is not a guaranteed normal wall minimum.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-one-sided-volume-v38-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-faired-margins-v38-surface-2026-11-23/FUL-authored-middle.npz';d=np.load(p);v=d['vertices'];ff=d['faces'];xy=v[:,:2]
tree=cKDTree(xy);radius=.65;neighbours=tree.query_ball_point(xy,radius)
bottom=np.empty(len(v))
for i,ids in enumerate(neighbours):
 ids=np.asarray(ids);dist2=np.sum((xy[ids]-xy[i])**2,axis=1)
 bottom[i]=np.min(v[ids,2]-np.sqrt(np.maximum(radius**2-dist2,0)))
# Top triangle positions and complete source-domain projection are unchanged.
# The lower envelope is an explicit new reverse, not inferred source anatomy.
mesh=tm.creation.extrude_triangulation(xy,ff,1.)
residual,ids=tree.query(mesh.vertices[:,:2]);assert residual.max()<1e-8
vertices=mesh.vertices.copy();vertices[:,2]=np.where(vertices[:,2]>.5,v[ids,2],bottom[ids]);mesh.vertices=vertices;mesh.fix_normals(multibody=False)
np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUL-one-sided-carved-volume.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V10 intermediate fixed front / new one-sided carved reverse · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED closed artist control, no printing','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Fixed exact V3 top triangles/full visible XY. Bottom at every original XY is min_j(Zj-sqrt(.65^2-distanceXY^2)), j original vertices within .65mm. Paired bottom is affine triangulation of these nodes. This sampled lower envelope is a NEW reverse, not source-recovered, continuous exact distance offset or global normal minimum.','top_and_XY_unchanged':True,'nominal_envelope_radius_mm':radius,'vertical_section_range_mm':[float((v[:,2]-bottom).min()),float((v[:,2]-bottom).max())],'watertight':bool(mesh.is_watertight),'zero_area':int(np.count_nonzero(mesh.area_faces==0)),'no_mechanics_or_installed_contact_claim':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
