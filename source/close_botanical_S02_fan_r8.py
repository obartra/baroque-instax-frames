"""Author whole fan8: preserve complete front7, close an explicit full return.

This avoids sampled-distance cavities. Artistic thickness/back choices are new,
not an approval or a calibrated normal wall. No original front face is deleted.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import CubicHermiteSpline,PchipInterpolator
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
I=ROOT/'build/botanical-S02-whole-fan-open-r7-2026-11-23'
O=ROOT/'build/botanical-S02-whole-fan-r8-2026-11-23';O.mkdir(exist_ok=True)
d=np.load(I/'whole-authored-middle-exact.npz');front=d['vertices'];ff=d['faces']
a=np.load(I/'complete-fold-transition-arrays.npz');Q=a['Q'];P=a['P'];N=len(Q)
nv=a['lip_z'].shape[1];nb=len(front)-(N-2)*(nv-1)
boundary=json.loads((I/'body-domain-diagnostic.json').read_text())['body_boundary_points']
fb=ff[np.all(ff<nb,axis=1)];assert len(fb)>0
rows=np.empty((N,nv),int);rows[:,0]=np.arange(N)
for j in range(N):
 if j in [0,N-1]:rows[j,:]=j
 else:rows[j,1:]=nb+(j-1)*(nv-1)+np.arange(nv-1)
assert np.array_equal(front[rows[:,-1],:2],a['lip_xy'][:,-1,:])
edges=np.unique(np.sort(np.r_[fb[:,[0,1]],fb[:,[1,2]],fb[:,[2,0]]],axis=1),axis=0)
length=np.linalg.norm(front[edges[:,0],:2]-front[edges[:,1],:2],axis=1)
w=1/np.maximum(length,.001)
A=coo_matrix((np.r_[w,w],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(nb,nb)).tocsr()
L=diags(np.asarray(A.sum(axis=1)).ravel())-A
screen=.35
fixed=np.arange(boundary);free=np.arange(boundary,nb)
T=np.zeros(nb);T[:N]=.85*np.tanh(np.linalg.norm(P-Q,axis=1)/.85)
T[0]=T[N-1]=0
T[free]=spsolve((L+diags(np.full(nb,screen)))[free][:,free],np.full(len(free),screen*.85)-L[free][:,fixed]@T[fixed])
assert T.min()>=-1e-10 and T.max()<=.850000001
# One shared complete throat boundary; the visible source front remains exact.
root=np.r_[0,N-1,np.arange(N,boundary)]
vv=front.tolist();back=np.empty(nb,int)
for j in range(nb):
 if j in root:back[j]=j
 else:back[j]=len(vv);vv.append([front[j,0],front[j,1],front[j,2]-T[j]])
faces=ff.tolist()+back[fb[:,::-1]].tolist()
# Compatible complete rolled section joins the existing true returning lip to
# the reverse at Q. Endpoint fibers collapse by topology at initial construction.
base_v=np.unique(np.r_[np.linspace(0,1,41),.68])
rend=PchipInterpolator([0,.30,.68,1],[0,.55,1,.79]).derivative()(1)
dx=P-Q
endz=front[rows[:,-1],2];startz=front[rows[:,-2],2]
slopez=(endz-startz)/(base_v[-1]-base_v[-2])
zback=front[:N,2]-T[:N]
# Fit an average actual reverse graph gradient at each full boundary station.
xy=front[:nb,:2];z=front[:nb,2]-T
mat=np.stack([xy[fb[:,1]]-xy[fb[:,0]],xy[fb[:,2]]-xy[fb[:,0]]],axis=1)
rhs=np.stack([z[fb[:,1]]-z[fb[:,0]],z[fb[:,2]]-z[fb[:,0]]],axis=1)
grad=np.linalg.solve(mat,rhs[...,None])[...,0]
vg=np.zeros((nb,2));counts=np.zeros(nb)
for k in range(3):np.add.at(vg,fb[:,k],grad);np.add.at(counts,fb[:,k],1)
vg/=np.maximum(counts,1)[:,None]
end_slope=np.sum(vg[:N]*(-.6*dx),axis=1)
t=np.linspace(1,2,45)
r=CubicHermiteSpline([1,2],[.79,0],[rend,-.6])(t)
assert np.all(r>=-1e-12) and np.all(r<=.79000001) and np.all(np.diff(r)<=1e-12)
rz=CubicHermiteSpline([1,2],np.stack([endz,zback]),np.stack([slopez,end_slope]),axis=0)(t).T
assert np.isfinite(rz).all() and np.ptp(rz)<10
ids=np.empty((N,len(t)),int);ids[:,0]=rows[:,-1];ids[:,-1]=back[:N]
for j in range(N):
 if j in [0,N-1]:ids[j,:]=j
 else:
  for k in range(1,len(t)-1):ids[j,k]=len(vv);vv.append([*(Q[j]+r[k]*dx[j]),rz[j,k]])
collapsed=0
for j in range(N-1):
 for k in range(len(t)-1):
  x,y,z0,w0=ids[j,k],ids[j+1,k],ids[j+1,k+1],ids[j,k+1]
  for f0 in [[x,y,z0],[x,z0,w0]]:
   if len(set(f0))==3:faces.append(f0)
   else:collapsed+=1
v=np.asarray(vv);f=np.asarray(faces);m=tm.Trimesh(v,f,process=False)
assert np.array_equal(v[:len(front)],front) and np.array_equal(f[:len(ff)],ff)
if m.volume<0:m.invert()
np.savez_compressed(O/'fan-exact-solid.npz',vertices=m.vertices,faces=m.faces)
np.savez_compressed(O/'paired-section-construction.npz',thickness=T,front_body_faces=fb,back_index=back,return_rows=ids,return_z=rz,return_r=r,return_parameter=t)
m.export(O/'S02-complete-fan-r8.stl');stl=tm.load(O/'S02-complete-fan-r8.stl',process=False)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR complete exact-front7 fan8 with new complete grayreturn/reverse; UNAPPROVED','input_sha256':hashlib.sha256((I/'whole-authored-middle-exact.npz').read_bytes()).hexdigest(),'construction':'Entire sourcefront7 vertices/faces unchanged. Full existing rolled-lip freeedge continues through compatible Hermite sections to new reverse at Q, no vertical cutout skirt or distance-neighborhood closing. Reverse graph thickness uses positive-weight screened whole graph with source-edge-width-compatible boundary; throat boundary shared by native index, all other boundaries retained. Numerical .85mm back/return poses are artistic inference, not normalwall/calibration.','whole_front_vertices_and_faces_exact':True,'native_vertices':len(v),'native_faces':len(f),'native_zero_faces':int((m.area_faces==0).sum()),'actualSTL_zero_faces':int((stl.area_faces==0).sum()),'native_closed':bool(m.is_watertight),'native_winding_consistent':bool(m.is_winding_consistent),'euler':int(m.euler_number),'components':[{'faces':len(c.faces),'signed_volume':float(c.volume),'closed':bool(c.is_watertight),'euler':int(c.euler_number)}for c in m.split(only_watertight=False)],'native_shared_endpoint_fibers':collapsed,'minimum_constructed_vertical_gap_interior':float(T[free].min()),'not_certificate':['global embedding','minimum normalwall','sourcegrayface/anatomy','actual source target','installed roots','strength/fit','printability/toolpaths'],'approved':False,'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes())
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=140)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):
 render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('Fan8 complete actual geometry; exact sourcefront7 + full return/reverse; UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
print('Fan8 closed',m.is_watertight,'Euler',m.euler_number,'native/STLzeros',int((m.area_faces==0).sum()),int((stl.area_faces==0).sum()),flush=True)
