"""Round the reverse of a source-domain carving while freezing all front faces.

New back/side geometry only. No spherical front growth or deleted ornament.
This remains an unapproved field-assisted comparative control.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-carved-reverse-v7-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-one-sided-volume-v6-2026-11-23/exact-solid.npz';d=np.load(p);v=d['vertices'];ff=d['faces']
topdata=np.load(ROOT/'build/botanical-LU-faired-margins-v3-surface-2026-11-23/LU-authored-middle.npz');distance,_=cKDTree(topdata['vertices']).query(v);topface=np.all((distance<1e-9)[ff],axis=1)
for _ in range(2):v,ff=tm.remesh.subdivide(v,ff);topface=np.repeat(topface,4)
frozen=np.zeros(len(v),bool);frozen[np.unique(ff[topface])]=True
contract=json.loads((ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json').read_text());edge=np.asarray(contract['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
db=shapely.distance(shapely.points(v[:,:2]),poly.boundary);frozen|=db>1.0
mesh=tm.Trimesh(v,ff,process=False);laplace=tm.smoothing.laplacian_calculation(mesh,pinned_vertices=np.flatnonzero(frozen));start=v.copy();blocked=0
for _ in range(20):
 proposed=v+.28*(laplace@v-v)
 free=~frozen;inside=shapely.covers(poly,shapely.points(proposed[free,:2]));ids=np.flatnonzero(free)[~inside];blocked+=len(ids);proposed[ids,:2]=v[ids,:2]
 v=proposed
mesh.vertices=v;np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'LU-carved-reverse.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V7 fixed front / shaped reverse · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED actual closed carving control','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'V6 exact front preserved by coplanar2x subdivision and pinned front vertices; reverse+side within1mm of edge faired20steps lambda.28, XY constrained within source-domain. Complete front is retained, no size/component filtering. New reverse is author geometry.','front_frozen_vertices':int(frozen.sum()),'all_frozen_max_displacement_mm':float(np.linalg.norm(v[frozen]-start[frozen],axis=1).max()),'side_reverse_max_displacement_mm':float(np.linalg.norm(v-start,axis=1).max()),'outside_domain_proposals_constrained':blocked,'is_volume':bool(mesh.is_volume),'zero_area':int(np.count_nonzero(mesh.area_faces==0)),'minimum_thickness_not_certified':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
