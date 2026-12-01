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
OUT=ROOT/'build/botanical-LU-one-sided-volume-v19-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-medium-faces-v19-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'];ff=d['faces'];xy=v[:,:2]
tree=cKDTree(xy)
import shapely
r=json.loads((ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json').read_text());edge=np.asarray(r['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f]);dist=shapely.distance(shapely.points(xy),poly.boundary);q=np.clip(dist/.55,0,1);q=q*q*(3-2*q);gap=.24+.36*q;bottom=v[:,2]-gap;radius=None
# Top triangle positions and complete source-domain projection are unchanged.
# The lower envelope is an explicit new reverse, not inferred source anatomy.
mesh=tm.creation.extrude_triangulation(xy,ff,1.)
residual,ids=tree.query(mesh.vertices[:,:2]);assert residual.max()<1e-8
vertices=mesh.vertices.copy();vertices[:,2]=np.where(vertices[:,2]>.5,v[ids,2],bottom[ids]);mesh.vertices=vertices;mesh.fix_normals(multibody=False)
np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'LU-one-sided-carved-volume.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V15 paired reverse fixed front / new one-sided carved reverse · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED closed artist control, no printing','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Exact V13 complete front retained. Paired vertical reverse gap .24margin to .60body within .55mm; no distance-neighbourhood borrowing of low points from adjacent lobes. Not a calibrated normal minimum or source back.','top_and_XY_unchanged':True,'nominal_envelope_radius_mm':radius,'vertical_section_range_mm':[float((v[:,2]-bottom).min()),float((v[:,2]-bottom).max())],'watertight':bool(mesh.is_watertight),'zero_area':int(np.count_nonzero(mesh.area_faces==0)),'no_mechanics_or_installed_contact_claim':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
