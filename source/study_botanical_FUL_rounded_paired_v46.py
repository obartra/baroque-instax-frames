"""Round source-domain carving edges while freezing the deep front interior.

New visible .12mm edge margin plus back/side geometry; no spherical front
growth or deleted ornament. Unapproved field-assisted artist control.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-FUL-tapered-carving-v46-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-one-sided-volume-v46-2026-11-23/exact-solid.npz';d=np.load(p);v=d['vertices'];ff=d['faces']
topdata=np.load(ROOT/'build/botanical-FUL-authored-edge-pose-v46-surface-2026-11-23/FUL-authored-middle.npz');distance,_=cKDTree(topdata['vertices']).query(v);original_top=distance<1e-9;topface=np.all(original_top[ff],axis=1)
contract=json.loads((ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json').read_text());edge=np.asarray(contract['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
db0=shapely.distance(shapely.points(v[:,:2]),poly.boundary);_,index=cKDTree(topdata['vertices'][:,:2]).query(v[:,:2]);topz=topdata['vertices'][index,2]
# V15 input already has its explicit paired vertical margin/body section.
v=v.copy()
for _ in range(2):v,ff=tm.remesh.subdivide(v,ff);topface=np.repeat(topface,4)
front=np.zeros(len(v),bool);front[np.unique(ff[topface])]=True
contract=json.loads((ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json').read_text());edge=np.asarray(contract['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
db=shapely.distance(shapely.points(v[:,:2]),poly.boundary);frozen=(front&(db>.12))|((~front)&(db>1.0))
mesh=tm.Trimesh(v,ff,process=False);laplace=tm.smoothing.laplacian_calculation(mesh,pinned_vertices=np.flatnonzero(frozen));start=v.copy();blocked=0
for _ in range(40):
 proposed=v+.28*(laplace@v-v)
 free=~frozen;inside=shapely.covers(poly,shapely.points(proposed[free,:2]));ids=np.flatnonzero(free)[~inside];blocked+=len(ids);proposed[ids,:2]=v[ids,:2]
 v=proposed
mesh.vertices=v;np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'FUL-carved-reverse.stl')
cap=tm.load(ROOT/'quality/manufacturing-seedhead-export-control-2026-11-23/flower-1-seedhead-exact-triangle-cleanup-control.stl');cap.apply_translation([0,0,1.5]);cap.export(OUT/'raised-valid-seedhead.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('FUL V46 tapered carving / retained interior · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new artist edge carving, not unchanged front or accepted sculpture','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'V6 back-only gap tapered to .24mm at source margin, transitions to its full one-sided .65 distance-envelope-derived gap within .65mm. Then2x subdivision; front interior beyond .12mm pinned, reverse interior beyond1mm pinned, remaining surfaces faired40steps lambda.28 within sourceXYdomain. Complete ornament retained. New geometry needs source/whole/normalwall/toolpath/physical evidence; .24mm author edge proposal is not calibrated printability.','fixed_vertices':int(frozen.sum()),'front_vertices_fixed':int((front&frozen).sum()),'front_vertices_changed':int((front&~frozen).sum()),'all_frozen_max_displacement_mm':float(np.linalg.norm(v[frozen]-start[frozen],axis=1).max()),'front_max_displacement_mm':float(np.linalg.norm(v[front]-start[front],axis=1).max()),'all_max_displacement_mm':float(np.linalg.norm(v-start,axis=1).max()),'outside_domain_proposals_constrained':blocked,'is_volume':bool(mesh.is_volume),'zero_area':int(np.count_nonzero(mesh.area_faces==0)),'minimum_thickness_not_certified':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
