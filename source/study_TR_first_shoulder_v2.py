"""Bounded first-shoulder whole-face deformation; main C control held exact."""
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-TR1-first-shoulder-v2-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'build/botanical-whole-TR-bodies-v3-2026-11-23/TR-U1-authored-chart.npz';d=np.load(P);xy,ff,base=d['xy'],d['faces'],d['z'];N=len(xy)
path=np.array([[805,217],[797,207],[793,199],[793,195],[794,192]],float);line=np.c_[(path[:,0]-627)*.0944206008583691,(628-path[:,1])*.0944206008583691];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];k/=k[-1];c=CubicSpline(k,line,bc_type='natural');ts=np.linspace(0,1,1800);_,ix=cKDTree(c(ts)).query(xy);t=ts[ix]
for _ in range(10):
 delta=c(t)-xy;one=c(t,1);two=c(t,2);den=np.sum(one*one+delta*two,axis=1);step=np.sum(delta*one,axis=1)/np.where(abs(den)>1e-10,den,1e-10);t=np.clip(t-np.clip(step,-.02,.02),0,1)
tangent=c(t,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-c(t))*normal,axis=1);distance=np.linalg.norm(xy-c(t),axis=1)
target=PchipInterpolator(k,[2.90,3.05,3.50,3.95,3.75])(t)-.32*np.maximum(-cross/.65,0)**1.5+.10*np.maximum(cross/.65,0)**1.5
active=np.flatnonzero((distance<1.15)&(t>.12));assert len(active)>0
tri=xy[ff];aa=tri[:,1]-tri[:,0];bb=tri[:,2]-tri[:,0];area2=np.abs(aa[:,0]*bb[:,1]-aa[:,1]*bb[:,0]);mass=np.zeros(N);np.add.at(mass,ff.ravel(),np.repeat(area2/6,3));rows=[];cols=[];vals=[]
for j in range(3):
 a=(j+1)%3;b=(j+2)%3;one=tri[:,a]-tri[:,j];two=tri[:,b]-tri[:,j];cot=np.sum(one*two,axis=1)/area2/2;rows.extend([ff[:,a],ff[:,b]]);cols.extend([ff[:,b],ff[:,a]]);vals.extend([cot,cot])
W=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(N,N)).tocsr();K=diags(np.asarray(W.sum(1)).ravel())-W;H=K.T@diags(1/mass)@K
# The whole flange has authored sections. Minimum-curvature displacement
# joins them to the unchanged primary around the explicit local interface.
weights=2500*mass[active]*(.2+.8*np.exp(-(distance[active]/.9)**4))
delta=spsolve((H[active][:,active]+diags(weights)).tocsc(),weights*(target[active]-base[active])-H[active]@base);z=base.copy();z[active]+=delta
outside=np.setdiff1d(np.arange(N),active);assert np.array_equal(z[outside],base[outside])
mesh=rounded_height_lamina(np.c_[xy,z],ff,.65);mesh.export(OUT/'TR-U1-whole-gathering.stl');np.savez_compressed(OUT/'authored-middle.npz',vertices=np.c_[xy,z],faces=ff,active_vertex_ids=active)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('TR-U1 · bounded whole first-shoulder pose · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED bounded anatomical whole-face deformation','input_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'source_axis_px':path.tolist(),'author_z_mm':[2.9,3.05,3.5,3.95,3.75],'active_radius_mm':1.15,'active_start_parameter':.12,'active_vertices':len(active),'all_other_middle_vertices_exact':True,'deformation':'Minimum-curvature final face under source-axis section poses; actual displacement on only this full flange, finite-element bi-Laplacian; no separate object, outline changes, texture or image depth','coefficient':2500,'mesh_sha256':hashlib.sha256((OUT/'TR-U1-whole-gathering.stl').read_bytes()).hexdigest(),'printed':False,'open':['Full primary/source turn and interface require exact independent review','Installed root/neighbor, thickness/toolpath/physical unproved']},indent=2)+'\n')
