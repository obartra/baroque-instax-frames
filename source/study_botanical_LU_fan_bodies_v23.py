"""Whole-face fan curvature proposal, explicitly inferred miniature anatomy.

Broad unequal convex/canted fields follow each complete source fan's different
flow. These change full face sections, not engraved negative lines or tubes.
Unchanged fine residual is subordinate; no source coordinates or faces removed.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,RegularGridInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from paths import ROOT
OUT=ROOT/'build/botanical-LU-fan-bodies-v23-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-medium-faces-v19-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))
upper=[('outer-sweep',[[114,449],[131,431],[150,420],[173,418]],[.8,1.1,.8,.24],[5.5,5.7,5.2,4.7],.65,.06),('middle-hanging',[[116,452],[133,440],[151,439],[162,446],[159,461]],[.65,.9,.9,.65,.35],[5.5,6.1,6.5,6.2,5.8],.50,-.12),('inner-hanging',[[113,455],[126,448],[138,449],[141,456]],[.5,.55,.55,.28],[5.7,6.2,6.25,5.8],.40,.10)]
lower=[('long-outward',[[130,609],[110,588],[87,570],[60,556],[45,555]],[.5,.7,.6,.65,.3],[3.9,4.2,4.6,4.0,3.4],.6,.05),('short-outward',[[127,606],[109,588],[87,579],[61,577],[51,577]],[.5,.55,.6,.4,.2],[3.8,4.4,4.7,4.2,3.8],.48,-.10),('returned-lower',[[130,608],[111,591],[94,587],[81,594],[69,600]],[.5,.6,.7,.65,.4],[4.,4.7,5.6,5.7,4.8],.72,.14)]
records=[]
def body(flows):
 fields=[];ww=[]
 for name,path,width,height,depth,cant in flows:
  path=np.asarray(path,float);xy=np.c_[(path[:,0]-627)*f,(628-path[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,xy,bc_type='natural');t=np.linspace(0,1,2000);s=curve(t);dist,ii=cKDTree(s).query(v[:,:2]);u=t[ii];tan=curve(u,1);tan/=np.linalg.norm(tan,axis=1,keepdims=True);normal=np.c_[-tan[:,1],tan[:,0]];cross=((v[:,:2]-s[ii])*normal).sum(1);w=np.interp(u,k,width);q=cross/w
  z=PchipInterpolator(k,height)(u)-depth*q*q/(1+q*q)+cant*np.tanh(q)
  fields.append(z);ww.append(-(dist/(w*1.12))**2);records.append({'id':name,'source_flow_px':path.tolist(),'whole_face_halfwidth_mm':width,'crest_z_authored_mm':height,'convex_section_depth_mm':depth,'unequal_cant_mm':cant})
 fields=np.asarray(fields);logw=np.asarray(ww);ww=np.exp(logw-logw.max(0));return (fields*ww).sum(0)/ww.sum(0)
h=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');fine=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h-gaussian_filter(h,3.0))(px[:,::-1])
# Whole visible hanging faces and outward fan with explicitly inferred shared
# root curves; no horizontal rectangular pose boundary crossing the leaf spine.
upper_domain=shapely.Polygon([[115,449],[126,437],[145,431],[163,432],[174,437],[170,446],[167,451],[167,459],[162,465],[155,465],[150,462],[148,457],[144,460],[138,458],[132,454],[125,463],[123,470],[116,475],[115,449]])
lower_domain=shapely.Polygon([[57.5,549],[77,555],[90,564],[108,581],[130,609],[118,608],[102,597],[90,592],[83,592],[79,596],[77,597.5],[76.5,602],[74,604.5],[68,604.5],[59.5,597],[58.5,595],[58.5,588],[60.5,584],[57,581.5],[52,581.5],[49.5,579],[49.5,576],[53.5,571],[44.5,564],[41.5,559],[41.5,554],[46,549.5],[55,550.5],[57.5,549]])
inside_up=shapely.covers(upper_domain.buffer(1e-6),shapely.points(px));inside_lo=shapely.covers(lower_domain.buffer(1e-6),shapely.points(px));inside=inside_up|inside_lo
old=v[:,2].copy();u=body(upper[1:])+.55*fine;l=body(lower)+.55*fine
target_delta=np.where(inside_up,u-old,np.where(inside_lo,l-old,0))
# Screened biharmonic whole-face displacement: preserve existing complete
# primary body elsewhere, make the shared root's value/slope continuous, allow
# source free ends their full convex bodies. This authors new anatomy, not a
# smoothing-based claim of exact source reproduction.
from scipy import sparse
from scipy.sparse.linalg import spsolve
xy=v[:,:2];rows=[];cols=[];vals=[]
for aa,bb,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,aa]]-xy[ff[:,cc]];g=xy[ff[:,bb]]-xy[ff[:,cc]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=(e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5;ia,ib=ff[:,aa],ff[:,bb]
 for x,y,z in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(x);cols.extend(y);vals.extend(z)
L=sparse.coo_matrix((vals,(rows,cols)),shape=(len(v),len(v))).tocsr();area=np.zeros(len(v));a=xy[ff[:,1]]-xy[ff[:,0]];b=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L
# Displacement may pass smoothly into the shared body. A hard polygon edge
# is not assumed to be a real cut or crease. Protect the actual gray return.
region=upper_domain.union(lower_domain);near=shapely.distance(shapely.points(px),region)*f<1.5
underturn=shapely.Polygon([[103,487],[119,471],[125,465],[131,461],[129,469],[126,472],[123,470],[116,475],[110,481],[106,490]])
pin_return=shapely.covers(underturn.buffer(1.5),shapely.points(px));ii=np.flatnonzero(near&~pin_return)
confidence=np.where(inside,25.,12.);delta=np.zeros(len(v));delta[ii]=spsolve(H[ii][:,ii]+sparse.diags(confidence[ii]),confidence[ii]*target_delta[ii]);v[:,2]+=delta
np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'LU-open-middle.ply')
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED artist whole-face fan proposal; not known source depth','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Source-specific whole hanging-face/lowerfan domains; screened biharmonic fullbody displacement within1.5mm of whole-face regions; targetweight25 inside,12 outside; actual gray underturn pinned with1.5px buffer; root not treated as hard polygon edge; broad whole-face convex and differently canted curve fields, blended over unequal complete source-facing upper hanging and lower outward fans. Source-derived narrow fine residual at.55 amplitude. Shared internal transitions smooth; main hook, gray underturn, Sbody and inward fork remain preceding proposal. Full sourceXY/triangles retained. No new detached stamp, negative-groove overlay, clipping or source-depth proof. All crease/root/face relationships require whole review.','whole_faces':records,'maximum_delta_z_mm':float(abs(v[:,2]-old).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
