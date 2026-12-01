"""Front-preserving paired normal-directed reverse with explicit safeguards.

New reverse construction, not triangle offset equivalence/minimum certificate.
No sampled neighbourhood searches pull a lobe's back toward another low lobe.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-normal-reverse-v14-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-fork-lofts-v13-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'];ff=d['faces'];top=tm.Trimesh(v,ff,process=False)
if np.median(top.face_normals[:,2])<0:top.invert();ff=top.faces
n=top.vertex_normals.copy();n[n[:,2]<0]*=-1
r=json.loads((ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json').read_text());a=np.asarray(r['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(a[:,0]-627)*f,(628-a[:,1])*f]);dist=shapely.distance(shapely.points(v[:,:2]),poly.boundary)
q=np.clip(dist/.55,0,1);q=q*q*(3-2*q);scale=q.copy();base=.45
cross2=lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0]
sign=cross2(v[ff[:,1],:2]-v[ff[:,0],:2],v[ff[:,2],:2]-v[ff[:,0],:2]);iterations=0
for iteration in range(200):
 xy=v[:,:2]-base*n[:,:2]*scale[:,None];area=cross2(xy[ff[:,1]]-xy[ff[:,0]],xy[ff[:,2]]-xy[ff[:,0]]);inside=shapely.covers(poly.buffer(1e-10),shapely.points(xy));bad=(area*sign<=0);ids=np.unique(np.r_[ff[bad].ravel(),np.flatnonzero(~inside)])
 if not len(ids):break
 scale[ids]*=.8;iterations+=1
else:raise RuntimeError('Unable to retain positive projected reverse triangles')
back=np.c_[xy,v[:,2]-base*(scale*n[:,2]+(1-scale))]
# Actual original top triangles provide the front at each proposed back XY.
# This is not unconstrained Delaunay interpolation across missing bays.
tri2=shapely.polygons(v[ff,:2]);tree=shapely.STRtree(tri2);pairs=tree.query(shapely.points(xy),predicate='covered_by');idx,face=pairs;u=v[ff[face,1],:2]-v[ff[face,0],:2];w=v[ff[face,2],:2]-v[ff[face,0],:2];delta=xy[idx]-v[ff[face,0],:2];det=u[:,0]*w[:,1]-u[:,1]*w[:,0];b=(delta[:,0]*w[:,1]-delta[:,1]*w[:,0])/det;c=(u[:,0]*delta[:,1]-u[:,1]*delta[:,0])/det;z=(1-b-c)*v[ff[face,0],2]+b*v[ff[face,1],2]+c*v[ff[face,2],2]
front=np.full(len(v),np.inf);np.minimum.at(front,idx,z)
assert np.all(np.isfinite(front))
clamp=np.maximum(back[:,2]-(front-.15),0);back[:,2]-=clamp
mesh=tm.creation.extrude_triangulation(v[:,:2],ff,1.);_,ids=cKDTree(v[:,:2]).query(mesh.vertices[:,:2]);points=mesh.vertices.copy();isfront=points[:,2]>.5;points[isfront]=v[ids[isfront]];points[~isfront]=back[ids[~isfront]];mesh.vertices=points;mesh.fix_normals(multibody=False)
np.savez_compressed(OUT/'exact-solid.npz',vertices=mesh.vertices,faces=mesh.faces);mesh.export(OUT/'LU-normal-directed-reverse.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V14 front retained / normal-directed reverse · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new reverse, exact front retained','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Nominal .45mm normal-directed displacement, fades to vertical margin. Adaptive XY scale keeps every reverse projected triangle positive and vertices inside existing polygon; no outside back growth. Actual original front triangle interpolation ensures back vertices at least .15 vertically below actual top, explicit clamp not normal minimum.','xy_scale_iterations':iterations,'max_downward_clamp_mm':float(clamp.max()),'clamped_back_vertices':int(np.count_nonzero(clamp)),'is_volume':bool(mesh.is_volume),'minimum_normal_skin_not_certified':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
