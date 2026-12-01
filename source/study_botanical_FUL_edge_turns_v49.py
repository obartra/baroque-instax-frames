"""Bounded whole-edge sculpting study, not a printable or approved master.

Keeps V47's whole miniature pose. Reposes the complete right descending face
and lower-left/narrow-return regions with broader curvature; locally rebalances
the radial fine cuts after that pose. Source XY and all triangles remain.
"""
import json, hashlib
from pathlib import Path
import numpy as np, trimesh as tm, shapely
from scipy.ndimage import gaussian_filter
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy import sparse
from scipy.sparse.linalg import spsolve
from paths import ROOT

OUT=ROOT/'build/botanical-FUL-edge-turns-v49-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-relief-pose-v47-surface-2026-11-23/FUL-authored-middle.npz'
d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691
px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))
# Smooth compact regional weights. These are artist regions, not segmentation
# of a proven petal count or measured source depths.
right=np.exp(-((px[:,0]-279)/29)**4-((px[:,1]-332)/27)**4)
left=np.exp(-((px[:,0]-154)/33)**4-((px[:,1]-359)/24)**4)
returned=np.exp(-((px[:,0]-198)/17)**4-((px[:,1]-365)/32)**4)
w=np.maximum.reduce([right,left,returned])
# Extend the existing exact surface only for filtering, using nearest sample
# outside the visible boundary. No outside sample becomes actual material.
from scipy.spatial import cKDTree
xs=np.arange(70,348);ys=np.arange(130,411);xx,yy=np.meshgrid(xs,ys)
_,ids=cKDTree(px).query(np.c_[xx.ravel(),yy.ravel()])
zgrid=v[ids,2].reshape(xx.shape)
sample=lambda a:RegularGridInterpolator((ys,xs),a)(px[:,::-1])
coarse=sample(gaussian_filter(zgrid,6.0))
medium=sample(gaussian_filter(zgrid,2.0))
# Alter primary local curvature, rather than overlaying a rolled bead. Retain
# .55 of the narrow fine residual and .75 of medium residual in affected areas.
target=coarse+.75*(medium-coarse)+.55*(v[:,2]-medium)
v[:,2]=(1-w)*v[:,2]+w*target
edge=np.asarray(json.loads((ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json').read_text())['study_visible_body_projection_px'])
poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
xy=v[:,:2];distance=shapely.distance(shapely.points(xy),poly.boundary)
# Continue a complete local outer turn from its interior. Boundary Z is free;
# XY and silhouette are fixed. A weak prior preserves unequal scallop roles.
rows=[];cols=[];vals=[]
for a,b,c in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,a]]-xy[ff[:,c]];g=xy[ff[:,b]]-xy[ff[:,c]]
 cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=(e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5
 ia,ib=ff[:,a],ff[:,b]
 for x,y,z in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(x);cols.extend(y);vals.extend(z)
L=sparse.coo_matrix((vals,(rows,cols)),shape=(len(v),len(v))).tocsr()
area=np.zeros(len(v));a=xy[ff[:,1]]-xy[ff[:,0]];b=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L
band=.30+.60*w;unknown=distance<band;ii=np.flatnonzero(unknown);kk=np.flatnonzero(~unknown)
prior=.08;v[ii,2]=spsolve(H[ii][:,ii]+sparse.eye(len(ii))*prior,-H[ii][:,kk]@v[kk,2]+prior*v[ii,2])
np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=v,faces=ff)
tm.Trimesh(v,ff,process=False).export(OUT/'FUL-open-middle.ply')
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole-edge artist proposal','input':str(p.relative_to(ROOT)),'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Regional source-XY right descending face, lower-left scallops and narrow lower return: Gaussian6px broad continuation plus.75 medium residual and.55 fine residual. Blend by compact unequal regional weights. Then cotangent minimum-curvature outer-turn continuation within .30+.60*regionalweight mm with .08 prior. XY/faces retained. No new perimeter bead, outer clipping, flat cap, or source-depth claim.','changed_z_range_mm':[float((v[:,2]-d['vertices'][:,2]).min()),float((v[:,2]-d['vertices'][:,2]).max())],'printed':False},indent=2)+'\n')
(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
