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
OUT=ROOT/'build/botanical-LU-fan-bodies-v21-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-medium-faces-v19-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))
upper=[('outer-sweep',[[114,449],[131,431],[150,420],[173,418]],[.8,1.1,.8,.24],[5.5,5.7,5.2,4.7],.65,.06),('middle-hanging',[[116,452],[133,440],[151,439],[162,446],[159,461]],[.65,.9,.9,.65,.35],[5.5,6.1,6.5,6.4,5.2],.80,-.12),('inner-hanging',[[113,455],[126,448],[138,449],[141,456]],[.5,.55,.55,.28],[5.7,6.2,6.25,5.2],.60,.10)]
lower=[('long-outward',[[130,609],[110,588],[87,570],[60,556],[45,555]],[.5,.7,.6,.65,.3],[3.9,4.2,4.6,4.0,3.4],.6,.05),('short-outward',[[127,606],[109,588],[87,579],[61,577],[51,577]],[.5,.55,.6,.4,.2],[3.8,4.4,4.7,4.2,3.8],.48,-.10),('returned-lower',[[130,608],[111,591],[94,587],[81,594],[69,600]],[.5,.6,.7,.65,.4],[4.,4.7,5.6,5.7,4.8],.72,.14)]
records=[]
def body(flows):
 fields=[];ww=[]
 for name,path,width,height,depth,cant in flows:
  path=np.asarray(path,float);xy=np.c_[(path[:,0]-627)*f,(628-path[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,xy,bc_type='natural');t=np.linspace(0,1,2000);s=curve(t);dist,ii=cKDTree(s).query(v[:,:2]);u=t[ii];tan=curve(u,1);tan/=np.linalg.norm(tan,axis=1,keepdims=True);normal=np.c_[-tan[:,1],tan[:,0]];cross=((v[:,:2]-s[ii])*normal).sum(1);w=np.interp(u,k,width);q=cross/w
  z=PchipInterpolator(k,height)(u)-depth*q*q/(1+q*q)+cant*np.tanh(q)
  fields.append(z);ww.append(-(dist/(w*1.12))**4);records.append({'id':name,'source_flow_px':path.tolist(),'whole_face_halfwidth_mm':width,'crest_z_authored_mm':height,'convex_section_depth_mm':depth,'unequal_cant_mm':cant})
 fields=np.asarray(fields);logw=np.asarray(ww);ww=np.exp(logw-logw.max(0));return (fields*ww).sum(0)/ww.sum(0)
h=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');fine=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h-gaussian_filter(h,3.0))(px[:,::-1])
# Source-facing upper fan only; the separate whole outer hook and gray
# underturn retain the preceding proposal. Smooth shared internal transitions.
up=smooth((175-px[:,0])/14)*smooth((px[:,0]-109)/10)*smooth((px[:,1]-422)/13)*smooth((475-px[:,1])/10)
lo=smooth((px[:,1]-548)/9)*smooth((614-px[:,1])/12)*smooth((125-px[:,0])/16)
old=v[:,2].copy();u=body(upper)+.55*fine;l=body(lower)+.55*fine
v[:,2]=(1-up)*v[:,2]+up*u;v[:,2]=(1-lo)*v[:,2]+lo*l
np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(OUT/'LU-open-middle.ply')
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED artist whole-face fan proposal; not known source depth','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Broad whole-face convex and differently canted curve fields, blended over unequal complete source-facing upper hanging and lower outward fans. Source-derived narrow fine residual at.55 amplitude. Shared internal transitions smooth; main hook, gray underturn, Sbody and inward fork remain preceding proposal. Full sourceXY/triangles retained. No new detached stamp, negative-groove overlay, clipping or source-depth proof. All crease/root/face relationships require whole review.','whole_faces':records,'maximum_delta_z_mm':float(abs(v[:,2]-old).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
