"""Artist-defined complete margin roles and lower-body pose on a retained field.

Uncalibrated source field remains a substrate. New edge heights and whole
lower-complex compression are explicit carving choices, not recovered depth.
Preserves source-specific interior face/rib organization and complete XY.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.interpolate import CubicSpline
from paths import ROOT
OUT=ROOT/'build/botanical-FUL-authored-edge-pose-v46-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-field-lamina-v38-2026-11-23/raw-integrated-exact-top.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];xy=v[:,:2];f=.0944206008583691;px=np.c_[xy[:,0]/f+627,628-xy[:,1]/f]
contract=ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json';arc=np.asarray(json.loads(contract.read_text())['study_visible_body_projection_px']);poly=shapely.Polygon(np.c_[(arc[:,0]-627)*f,(628-arc[:,1])*f]);dist=shapely.distance(shapely.points(xy),poly.boundary)
# Repose the WHOLE lower complex from proximal gathering to complete lower
# margin. Retain its varied sculpture, reduce its inflated peak relative to
# the whole flower; no isolated tip flags or flattened maximum plane.
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
w=smooth((px[:,1]-305)/34)*smooth((256-px[:,0])/28)
v[:,2]=(1-w)*v[:,2]+w*(5.+.55*(v[:,2]-5.))
# Source boundary roles are unequal. Most bright free margins need not fall
# toward background depth; the two substantial outside lobes remain lower.
k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))];k/=k[-1]
ii=np.array([0,3,7,10,12,16,22,25,29,31,33,36,39,43,46,48,52,58,63,68,74,78,82,84]);zz=np.array([7.1,7.4,7.7,7.2,6.1,6.7,6.8,6.5,6.1,5.9,5.9,5.7,5.5,5.3,5.5,5.8,6.4,6.2,5.2,6.3,6.6,6.4,6.8,7.1]);curve=CubicSpline(k[ii],zz,bc_type='periodic')
edges=np.sort(np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1);edges,count=np.unique(edges,axis=0,return_counts=True);boundary=np.unique(edges[count==1]);a=arc[:-1];b=arc[1:];ab=b-a;vv=px[boundary,None,:]-a;u=np.clip(np.sum(vv*ab,axis=2)/np.sum(ab*ab,axis=1),0,1);near=a+u[:,:,None]*ab;distance=np.sum((px[boundary,None,:]-near)**2,axis=2);j=np.argmin(distance,axis=1);s=k[j]+u[np.arange(len(boundary)),j]*(k[j+1]-k[j]);v[boundary,2]=curve(s)
# Curvature-minimizing continuation through each whole outside-face margin.
rows=[];cols=[];values=[]
for a,b,c in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,a]]-xy[ff[:,c]];g=xy[ff[:,b]]-xy[ff[:,c]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];weight=np.sum(e*g,axis=1)/np.maximum(abs(cross),1e-12)*.5;ia=ff[:,a];ib=ff[:,b]
 for x,y,z in [(ia,ib,-weight),(ib,ia,-weight),(ia,ia,weight),(ib,ib,weight)]:rows.extend(x);cols.extend(y);values.extend(z)
L=sparse.coo_matrix((values,(rows,cols)),shape=(len(v),len(v))).tocsr();area=np.zeros(len(v));e=xy[ff[:,1]]-xy[ff[:,0]];g=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L;unknown=dist<.8;unknown[boundary]=False;ids=np.flatnonzero(unknown);fixed=np.flatnonzero(~unknown);rhs=-(H[ids][:,fixed]@v[fixed,2])+.03*v[ids,2];v[ids,2]=spsolve(H[ids][:,ids]+sparse.eye(len(ids))*.03,rhs)
np.savez_compressed(OUT/'FUL-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'FUL-open-middle.ply');(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED artist margin and complete lower-body pose','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'boundary_role_control_indices':ii.tolist(),'boundary_authored_z_mm':zz.tolist(),'whole_lower_pose':'Smooth proximal305–339px and right256–228px transition; complete lower field Z becomes5+.55*(Z-5). No tip-only edits or clipped/flattened peaks.','outside_face_continuation':'Exact new whole boundaryZ plus fixed interior beyond.8mm; cotan minimumcurvature with.03 original-field prior through band.','source_depth_uncalibrated_and_all_new_pose_inferred':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
