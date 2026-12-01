"""AUTHOR structural diagnostic only; no carving/fit/print approval."""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-closed-contact-ground-v1-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-whole-context-v15-2026-11-23/surroundings-open-exact.npz';d=np.load(P);v=d['vertices'];f=d['faces'];front=tm.Trimesh(v,f,process=False);assert (front.face_normals[:,2]>0).all();N=len(v);a=v.copy();a[:,2]=0
# Explicit solid with same complete front graph and whole-source domain;
# back0 is a disclosed new manufacturing construction, not observed antique.
# All boundary circuits including actual ground windows are kept. No face or
# component selection. This does not alter front/rim/flower geometry.
edges=front.edges;u,inv,c=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True);assert c.max()<=2;be=edges[c[inv]==1];aa,bb=be.T
side=np.vstack([np.c_[aa,aa+N,bb+N],np.c_[aa,bb+N,bb]])
vv=np.vstack([v,a]);ff=np.vstack([f,f[:,::-1]+N,side]);m=tm.Trimesh(vv,ff,process=False);assert np.array_equal(m.vertices[:N],v)and np.array_equal(m.faces[:len(f)],f)
np.savez_compressed(O/'ground-exact-solid.npz',vertices=vv,faces=ff);m.export(O/'closed-contact-ground-v1.stl')
t=m.vertices.astype('f4').astype('f8')[m.faces];q=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);shells=m.split(only_watertight=False)
meta=dict(status='AUTHOR ENGINEERING DIAGNOSTIC ONLY, unapproved sourcefield/contacts and underside; not printable frame',input_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),construction='Same complete WHOLE15 field front vertices/faces exactly, explicit bed0 reverse and side circuits along all actual domain exterior/interior boundaries. Flat back is modern structural hypothesis, not visible pad/expanded silhouette or accepted historical reverse. No new field front or flower/rim changes. All shells retained. Mechanical pockets/back/clip fit not yet integrated. Does not join organs or approve their roots.',front_vertex_and_face_arrays_exact=True,source_projection_unchanged=True,faces=len(ff),vertices=len(vv),minimum_front_Z=float(v[:,2].min()),native_zero_faces=int((m.area_faces==0).sum()),float32_cast_zero_faces=int((np.linalg.norm(q,axis=1)==0).sum()),closed=bool(m.is_watertight),winding=bool(m.is_winding_consistent),shells=[dict(faces=len(x.faces),signed_volume=float(x.volume),closed=bool(x.is_watertight))for x in shells],limits=['No independent carving/contacts/structural/normalwall/manufacturing approval','No matching back/magnet/camera/printer integration','Own planar graph/positive roof geometry not all-triangle embedding/global wall proof','No slicing/printing/publication'],printed=False)
(O/'study.json').write_text(json.dumps(meta,indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps({k:v for k,v in meta.items()if k not in ['shells','limits']},indent=2),flush=True)
fig,axs=plt.subplots(2,2,figsize=(13,11),dpi=145)
for ax,(name,e,a)in zip(axs.flat,[('unchanged field front',90,-90),('left',20,-125),('right',20,-55),('new reverse, mechanical recesses pending',-85,-90)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1150);ax.set_title(name)
fig.suptitle('Closed contact ground structural study; UNAPPROVED / NOT A COMPLETE FRAME');fig.tight_layout();fig.savefig(O/'actual-closed-ground-four.png');plt.close(fig)
