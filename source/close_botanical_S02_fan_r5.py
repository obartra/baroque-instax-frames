"""AUTHOR distance-neighborhood closure of exact open fan5. No art pass."""
from pathlib import Path
import json,sys,numpy as np,trimesh as tm,hashlib
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
I=ROOT/'build/botanical-S02-whole-fan-open-r5-2026-11-23';O=ROOT/'build/botanical-S02-whole-fan-r5-2026-11-23';O.mkdir(exist_ok=True);d=np.load(I/'whole-authored-middle-exact.npz');surface=tm.Trimesh(d['vertices'],d['faces'],process=False)
maxstep=.035;sv,sf=tm.remesh.subdivide_to_size(surface.vertices,surface.faces,max_edge=maxstep,max_iter=12);sm=tm.Trimesh(sv,sf,process=False);assert sm.edges_unique_length.max()<=maxstep*1.000001;np.savez_compressed(O/'sampling-triangles-exact.npz',vertices=sv,faces=sf)
tree=cKDTree(sv);radius=.14;pitch=.04;lo=sv.min(0)-radius*2;hi=sv.max(0)+radius*2;axes=[np.arange(a,b+pitch,pitch)for a,b in zip(lo,hi)];field=np.empty(tuple(map(len,axes)),dtype='f4');yz=np.stack(np.meshgrid(axes[1],axes[2],indexing='ij'),-1).reshape(-1,2)
print('sampling',len(sv),'fieldshape',field.shape,flush=True)
for i,x in enumerate(axes[0]):
 field[i]=tree.query(np.c_[np.full(len(yz),x),yz],workers=3)[0].reshape(len(axes[1]),len(axes[2]))-radius
 if i%80==0:print('slice',i,'of',len(axes[0]),flush=True)
rawfield=field.copy();guard=1e-5;near=abs(field)<guard;field[near]=np.where(field[near]<0,-guard,guard);assert np.array_equal(rawfield<0,field<0)
ve,fa,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);ve=ve.astype('f8')+lo;m=tm.Trimesh(ve,fa,process=False)
if m.volume<0:m.invert()
np.savez_compressed(O/'fan-exact-solid.npz',vertices=m.vertices,faces=m.faces);np.savez_compressed(O/'raw-field.npz',field=rawfield,origin=lo,pitch=pitch,guard=guard);m.export(O/'S02-complete-fan-r5.stl')
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=140)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('S02 fan5 constant-distance whole new volume; no reverse/whole/master approval');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR new full fan+lip closed study, no inherited approvals, accessories/root absent','open_input_sha256':hashlib.sha256((I/'whole-authored-middle-exact.npz').read_bytes()).hexdigest(),'construction':'Explicit union sampled constant-radius .14mm neighborhoods, .04mm MCgrid, full source-owned open chartnew5. AllMCboundariesretained; sign-preserving1e-5 fieldconditioning, not motion bound. No facet/cavity/component deletion. Sourceunknownreverse artistinference, nominalskinnotmeasuredwall/calibration.','sample_maxedge_mm':float(sm.edges_unique_length.max()),'sample_area':[float(surface.area),float(sm.area)],'samples':len(sv),'grid_shape':list(field.shape),'guarded_samples':int(near.sum()),'native':{'vertices':len(ve),'faces':len(fa),'closed':bool(m.is_watertight),'zeros':int((m.area_faces==0).sum())},'printed':False},indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('fan5 complete',flush=True)
