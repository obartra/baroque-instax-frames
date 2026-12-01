"""Whole upper-right corolla artist proposal from its own complete source body.
Source field is substrate, never recovered anatomy. No petal-count slicing.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy import sparse
from scipy.sparse.linalg import spsolve
from paths import ROOT
out=ROOT/'build/botanical-FUR-whole-carving-v1-surface-2026-11-23';out.mkdir(exist_ok=True)
cp=ROOT/'quality/source-upper-flower-domains-2026-11-23/source-contract.json';q=json.loads(cp.read_text())['flowers'][0];edge=np.asarray(q['complete_visible_footprint_px']);poly=shapely.Polygon(edge);boundary=[]
for a,b in zip(edge[:-1],edge[1:]):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)))),endpoint=False):boundary.append(a+t*(b-a))
boundary=np.asarray(boundary);lo=np.floor(edge.min(0));hi=np.ceil(edge.max(0));xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));inside=shapely.contains_xy(poly,xx,yy);pts=np.vstack([boundary,np.c_[xx[inside],yy[inside]]]);segments=np.c_[np.arange(len(boundary)),np.roll(np.arange(len(boundary)),-1)];t=triangle.triangulate({'vertices':pts,'segments':segments},'pQ');px=t['vertices'];ff=t['triangles'][:,::-1];f=.0944206008583691;xy=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f]
hp=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(hp);broad=gaussian_filter(h,4.);fine=h-broad;sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1]);z=1.3+.62*(sample(broad)-1.3)+.7*sample(fine)
dist=shapely.distance(shapely.points(px),poly.boundary)*f;rows=[];cols=[];vals=[]
for aa,bb,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,aa]]-xy[ff[:,cc]];g=xy[ff[:,bb]]-xy[ff[:,cc]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=(e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5;ia,ib=ff[:,aa],ff[:,bb]
 for a,b,w in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(a);cols.extend(b);vals.extend(w)
L=sparse.coo_matrix((vals,(rows,cols)),shape=(len(xy),len(xy))).tocsr();area=np.zeros(len(xy));a=xy[ff[:,1]]-xy[ff[:,0]];b=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L;ii=np.flatnonzero(dist<.40);kk=np.flatnonzero(dist>=.40);prior=.1;z[ii]=spsolve(H[ii][:,ii]+sparse.eye(len(ii))*prior,-H[ii][:,kk]@z[kk]+prior*z[ii])
np.savez_compressed(out/'FUR-authored-middle.npz',vertices=np.c_[xy,z],faces=ff);(out/'projection-contract.json').write_text(json.dumps({'status':'Complete proposed visible flower domain, not hidden anatomy or mandatory cutedge','study_visible_body_projection_px':edge.tolist(),'source_contract_sha256':hashlib.sha256(cp.read_bytes()).hexdigest()},indent=2)+'\n');(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED artist whole corolla; no inherited shape/print approval','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [cp,hp]],'construction':'Complete own source corolla with .62 broad Gaussian4px pose around1.3mm, .7 fine residual, cotan minimumcurvature whole outerface continuation .40mm band,.1prior. Interior creases not cuts. Neither uniformly deep bowl nor cloned largeflower. No neighbouring bud/leaf merged into flower; source geometry/section/hiddenZ remain to be independently reviewed.','printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
