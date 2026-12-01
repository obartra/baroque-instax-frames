"""Unapproved LU density control from a declared existing field.

Retains the stored scalar field's values and source-owned complete visible LU
projection. This is neither native-STL preservation nor accepted primary
anatomy. The underside is an explicit new thin section, not a floor-to-relief
column. All fields/regions and the inferred root remain reviewable.
"""
import json, hashlib
from pathlib import Path
import numpy as np
import trimesh as tm
import shapely
import triangle
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

OUT=ROOT/'build/botanical-LU-field-lamina-v1-2026-11-23'
OUT.mkdir(exist_ok=True)
contract=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json'
source=json.loads(contract.read_text())
edge=np.asarray(source['study_visible_body_projection_px'],float)
polygon=shapely.Polygon(edge)
assert polygon.is_valid
# Subdivide only along the existing straight boundary, without smoothing,
# buffering or replacing the visible underturned face by an internal contour.
boundary=[]
for a,b in zip(edge[:-1],edge[1:]):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)))),endpoint=False):boundary.append(a+t*(b-a))
boundary=np.asarray(boundary)
lo=np.floor(edge.min(0)).astype(int);hi=np.ceil(edge.max(0)).astype(int)
xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
inside=shapely.contains_xy(polygon,xx,yy)
grid=np.c_[xx[inside],yy[inside]]
# Exactly retain every original integer-grid point inside the chosen patch.
# Triangle receives no area/quality refinement option, so no new interior
# samples or arbitrary Delaunay smoothing are silently introduced.
xy=np.vstack([boundary,grid]);segments=np.c_[np.arange(len(boundary)),np.roll(np.arange(len(boundary)),-1)]
tri=triangle.triangulate(dict(vertices=xy,segments=segments),'pQ')
xy=tri['vertices'];ff=tri['triangles']
f=.0944206008583691
world=np.c_[(xy[:,0]-627)*f,(628-xy[:,1])*f]
outputs=[]
for name,rel in [('raw-integrated','studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy'),('period-refined','studies/period-catalog-six/16-Rocaille-Botanical-Garland-final-height.npy')]:
 p=ROOT/rel;field=np.load(p)
 top=RegularGridInterpolator((np.arange(field.shape[0]),np.arange(field.shape[1])),field,bounds_error=True)(xy[:,::-1])
 # Paired vertical underside: .60 mm in the body, .26 at free margins.
 # This author section is NOT a calibrated normal minimum or print approval.
 distance=shapely.distance(shapely.points(xy),polygon.boundary)*f
 q=np.clip(distance/.38,0,1);q=q*q*(3-2*q)
 section=.26+.34*q
 mesh=tm.creation.extrude_triangulation(world,ff,1.)
 # Extrude preserves the input XY in both skins; explicit lookup avoids
 # depending on its vertex ordering.
 from scipy.spatial import cKDTree
 residual,ids=cKDTree(world).query(mesh.vertices[:,:2]);assert residual.max()<1e-8
 vertices=mesh.vertices.copy();vertices[:,2]=np.where(vertices[:,2]>.5,top[ids],top[ids]-section[ids]);mesh.vertices=vertices
 mesh.fix_normals(multibody=False)
 np.savez_compressed(OUT/f'{name}-exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
 mesh.export(OUT/f'{name}-LU-lamina.stl')
 np.savez_compressed(OUT/f'{name}-exact-top.npz',vertices=np.c_[world,top],faces=ff[:,::-1])
 records={'name':name,'field':rel,'field_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(mesh.vertices),'triangles':len(mesh.faces),'watertight':bool(mesh.is_watertight),'is_volume':bool(mesh.is_volume),'zero_area':int(np.count_nonzero(mesh.area_faces==0)),'z_range_mm':[float(top.min()),float(top.max())],'original_grid_points_retained':len(grid),'not_historical_anatomy':True}
 outputs.append(records)
 fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
 for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('reverse rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(mesh,np.array([.60]*3))],e,a,width=800,light_direction=l);ax.set_title(title)
 fig.suptitle(f'LU {name} field / thin new underside · UNAPPROVED comparative control');fig.tight_layout();fig.savefig(OUT/f'{name}-actual-views.png');plt.close(fig)
 print(json.dumps(records),flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED field comparative control; no print or anatomy acceptance','projection_contract_sha256':hashlib.sha256(contract.read_bytes()).hexdigest(),'boundary':'Complete visible LU study projection, including underturned gray face. Short lower root inferred. No buffering or largest-component filtering. Not concealed whole organ.','section_proposal':'vertical .60mm body, .26mm margin, .38mm continuous underside transition. Top unchanged from declared fields. Not normal thickness calibration.','mechanics':'none; isolated visible-carving comparison only','records':outputs,'printed':False},indent=2)+'\n')
(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
