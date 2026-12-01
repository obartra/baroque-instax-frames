"""Unapproved thin-plate continuation of a declared legacy-field LU interior.

All unchanged fine/medium interior values are explicit. The free-margin band
is newly authored minimum-curvature continuation, not recovered source depth.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-faired-margins-v16-surface-2026-11-23';OUT.mkdir(exist_ok=True)
B=ROOT/'build/botanical-LU-field-lamina-v1-2026-11-23'
p=B/'raw-integrated-exact-top.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];xy=v[:,:2]
contract=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json';r=json.loads(contract.read_text());edge=np.asarray(r['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f]);distance=shapely.distance(shapely.points(xy),poly.boundary)
# Finite-element cotangent Laplacian on the exact 2D triangulation.
rows=[];cols=[];values=[]
for a,b,c in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,a]]-xy[ff[:,c]];g=xy[ff[:,b]]-xy[ff[:,c]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];weight=np.sum(e*g,axis=1)/np.maximum(abs(cross),1e-12)*.5
 ia=ff[:,a];ib=ff[:,b]
 for x,y,w in [(ia,ib,-weight),(ib,ia,-weight),(ia,ia,weight),(ib,ib,weight)]:rows.extend(x);cols.extend(y);values.extend(w)
L=sparse.coo_matrix((values,(rows,cols)),shape=(len(v),len(v))).tocsr()
area=np.zeros(len(v));e=xy[ff[:,1]]-xy[ff[:,0]];g=xy[ff[:,2]]-xy[ff[:,0]];trianglearea=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],trianglearea/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L
# Fix the entire interior beyond .30mm exactly. Source boundary topology and
# XY are unchanged. Newly inferred margin Z minimizes curvature, with a quiet
# prior to exclude unconstrained free-lobe drift, not image-shading recovery.
px=np.c_[xy[:,0]/f+627,628-xy[:,1]/f];local_width=np.where((px[:,0]>118)&(px[:,0]<170)&(px[:,1]>437)&(px[:,1]<479),.12,.30);unknown=distance<local_width;known=~unknown;ids=np.flatnonzero(unknown);fixed=np.flatnonzero(known)
prior=.03
rhs=-(H[ids][:,fixed]@v[fixed,2])+prior*v[ids,2]
v[ids,2]=spsolve(H[ids][:,ids]+sparse.eye(len(ids))*prior,rhs)
mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);mesh.export(OUT/'LU-open-middle.ply');display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('reverse rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(title)
fig.suptitle('LU narrower margin / retained carving continuation · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN new artist margin proposal, not accepted primary anatomy','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'projection_contract_sha256':hashlib.sha256(contract.read_bytes()).hexdigest(),'construction':'Cotan minimum-curvature continuation of fixed source-field interior beyond .30mm; weak .03 original-field prior. Complete XY unchanged. New margin/root/contact Z unapproved.','unknown_vertices':len(ids),'fixed_vertices':len(fixed),'z_range_mm':[float(v[:,2].min()),float(v[:,2].max())],'max_delta_mm':float(abs(v[:,2]-d['vertices'][:,2]).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
