"""Source-specific complete FLR v3 whole-turn hierarchy artist proposal, not a petal stamp.

Declared source field is a carving substrate, not recovered anatomy. Complete
outside faces and source-owned contour remain; exposed turns and medium detail
are deliberately reposed and continued. New source/whole art review required.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy import sparse
from scipy.sparse.linalg import spsolve
from paths import ROOT
OUT=ROOT/'build/botanical-FLR-whole-carving-v3-surface-2026-11-23';OUT.mkdir(exist_ok=True)
c=ROOT/'build/volumetric-botanical-v19-2026-11-22/source-flower-boundaries.json';q=next(a for a in json.loads(c.read_text())['flowers'] if a['id']=='FLR');edge=np.asarray(q['outline_px'],float);poly=shapely.Polygon(edge)
boundary=[]
for a,b in zip(edge[:-1],edge[1:]):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)))),endpoint=False):boundary.append(a+t*(b-a))
boundary=np.asarray(boundary);lo=np.floor(edge.min(0)).astype(int);hi=np.ceil(edge.max(0)).astype(int);xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));inside=shapely.contains_xy(poly,xx,yy)
xy=np.vstack([boundary,np.c_[xx[inside],yy[inside]]]);segments=np.c_[np.arange(len(boundary)),np.roll(np.arange(len(boundary)),-1)];t=triangle.triangulate({'vertices':xy,'segments':segments},'pQ');px=t['vertices'];ff=t['triangles'][:,::-1]
f=.0944206008583691;world=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f];p=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(p);broad=gaussian_filter(h,5.);fine=h-broad
sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1])
z=1.3+.62*(sample(broad)-1.3)+.65*sample(fine)
# Whole unequal source corolla, not previous five guessed radial panels.
# Continue exposed outer faces from a deeper interior band, letting the full
# free margin turn without inventing a constant outline bead.
# Whole turning-face hierarchy proposal. The old wide fine residual promoted
# a diagonal line into a crown pinch. Separate the actual narrow line scale
# from the broad turn, rather than decorating or capping that pinch.
g9=gaussian_filter(h,9.);g7=gaussian_filter(h,7.);g2=gaussian_filter(h,2.)
right=np.exp(-((px[:,0]-1180)/35)**4-((px[:,1]-879)/30)**4)
left=np.exp(-((px[:,0]-1073)/32)**4-((px[:,1]-885)/34)**4)
rt=1.3+.62*(sample(g9)-1.3)+.55*sample(h-g2)+.30
lt=1.3+.62*(sample(g7)-1.3)+.55*sample(h-g2)+.18
z=(1-right)*z+right*rt;z=(1-left)*z+left*lt
weight=np.maximum(left,right)
distance=shapely.distance(shapely.points(px),poly.boundary)*f;rows=[];cols=[];vals=[]
for a,b,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=world[ff[:,a]]-world[ff[:,cc]];g=world[ff[:,b]]-world[ff[:,cc]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=(e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5;ia,ib=ff[:,a],ff[:,b]
 for x,y,w in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(x);cols.extend(y);vals.extend(w)
L=sparse.coo_matrix((vals,(rows,cols)),shape=(len(world),len(world))).tocsr();area=np.zeros(len(world));e=world[ff[:,1]]-world[ff[:,0]];g=world[ff[:,2]]-world[ff[:,0]];a=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],a/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L;band=.65+.30*weight;ii=np.flatnonzero(distance<band);kk=np.flatnonzero(distance>=band);prior=.08;z[ii]=spsolve(H[ii][:,ii]+sparse.eye(len(ii))*prior,-H[ii][:,kk]@z[kk]+prior*z[ii])
v=np.c_[world,z];np.savez_compressed(OUT/'FLR-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'FLR-open-middle.ply');(OUT/'projection-contract.json').write_text(json.dumps({'status':'Complete proposed visible source-owned FLR domain, not hidden-organ truth','study_visible_body_projection_px':edge.tolist(),'original_contract':str(c.relative_to(ROOT)),'original_contract_sha256':hashlib.sha256(c.read_bytes()).hexdigest()},indent=2)+'\n')
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED complete new corolla, not isolated/sculptural/print pass','input_field_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Own FLR full-domain1px triangulation and baseline v1 pose retained outside two source-specific whole turning-face regions. Right1180,879 radii35,30px: Gaussian9 broad scaled.62 plus narrow H-Gaussian2 residual.55 and .30mm authored posture offset. Left1073,885 radii32,34: Gaussian7 broad .62 plus same narrow residual .55 and .18mm posture. Smooth fourth-power regional blend; no crease treated as body cut. Full outer-turn cotan minimumcurvature band .65mm broadens to.95mm locally,.08prior. These are new anatomy/medium/fine choices needing whole source review; no inherited primary-body approval. No old petal-count segmentation, source inside-face masks, constant added edge bead or cropped outside lobes. All Z/hidden reverse are artist proposals, not recoverable source depth.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
