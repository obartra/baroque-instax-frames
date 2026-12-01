"""AUTHOR fan20 whole-volume study using closest-triangle unsigned distances.

This is a Float32 MeshLib distance volume, not exact real arithmetic, a measured
wall or an approval. Unlike earlier sampled-vertex neighborhoods, every input
triangle participates. All resulting boundaries are retained.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm
import meshlib.mrmeshpy as mr,meshlib.mrmeshnumpy as mn
from skimage.measure import marching_cubes
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

I=ROOT/'build/botanical-S02-whole-fan-open-r20-2026-11-23'
O=ROOT/'build/botanical-S02-whole-fan-r20-2026-11-23'
O.mkdir(exist_ok=True)
d=np.load(I/'whole-authored-middle-exact.npz');v=d['vertices'];f=d['faces']
mesh=mn.meshFromFacesVerts(f.astype('i4'),v.astype('f4'),duplicateNonManifoldVertices=False)
assert np.array_equal(mn.getNumpyVerts(mesh),v.astype('f4'))
assert np.array_equal(mn.getNumpyFaces(mesh.topology),f)

# Independent simple asymmetric triangle control checks order and voxel center
# convention against the analytical distance to its planar interior.
control=mn.meshFromFacesVerts(np.array([[0,1,2]],'i4'),np.array([[0,0,0],[4,0,0],[0,3,0]],'f4'))
cp=mr.MeshToDistanceVolumeParams();cp.dist.signMode=mr.SignDetectionMode.Unsigned
cp.dist.nullOutsideMinMax=False;cp.vol.origin=mr.Vector3f(.1,.2,-.45)
cp.vol.voxelSize=mr.Vector3f(.1,.2,.15);cp.vol.dimensions=mr.Vector3i(3,2,5)
ca=mn.getNumpy3Darray(mr.meshToDistanceVolume(control,cp))
expected=np.broadcast_to(abs(-.45+(np.arange(5)+.5)*.15),ca.shape)
assert ca.shape==(3,2,5) and np.allclose(ca,expected,atol=1e-6)

radius=.055;pitch=.025
lo=v.min(0)-radius*2;hi=v.max(0)+radius*2
dims=np.ceil((hi-lo)/pitch).astype(int)+1
p=mr.MeshToDistanceVolumeParams();p.dist.signMode=mr.SignDetectionMode.Unsigned
p.dist.nullOutsideMinMax=False;p.vol.origin=mr.Vector3f(*(lo-pitch/2))
p.vol.voxelSize=mr.Vector3f(pitch,pitch,pitch);p.vol.dimensions=mr.Vector3i(*map(int,dims))
print('Closest-triangle distance grid',dims.tolist(),flush=True)
field=mn.getNumpy3Darray(mr.meshToDistanceVolume(mesh,p)).copy()-radius
assert field.shape==tuple(dims) and np.isfinite(field).all()
raw=field.copy();guard=1e-5;near=abs(field)<guard
field[near]=np.where(field[near]<0,-guard,guard)
assert np.array_equal(raw<0,field<0)
ve,fa,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False)
ve=ve.astype('f8')+lo;m=tm.Trimesh(ve,fa,process=False)
if m.volume<0:m.invert()
np.savez_compressed(O/'fan-exact-solid.npz',vertices=m.vertices,faces=m.faces)
np.savez_compressed(O/'distance-field.npz',raw_distance_minus_radius=raw,origin=lo,pitch=pitch,guard=guard)
np.savez_compressed(O/'distance-input-Float32-mesh.npz',vertices=mn.getNumpyVerts(mesh),faces=mn.getNumpyFaces(mesh.topology))
m.export(O/'S02-complete-fan-r20.stl')
components=[{'faces':len(c.faces),'signed_volume':float(c.volume),'closed':bool(c.is_watertight),'euler':int(c.euler_number)}for c in m.split(only_watertight=False)]
stl=tm.load(O/'S02-complete-fan-r20.stl',process=False)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR complete closed fan20 study, not complete shell or print master; no approval','input_sha256':hashlib.sha256((I/'whole-authored-middle-exact.npz').read_bytes()).hexdigest(),'construction':'Float32 closest-triangle unsigned distance to complete new fan20 middle, radius.055mm implicit neighborhood, .025mm grid and MC. No sampled-vertex distance. All MC boundaries retained; global winding only. Guard1e-5 preserves all grid signs, not a geometry motion or wall bound.','grid_shape':dims.tolist(),'native_vertices':len(m.vertices),'native_faces':len(m.faces),'native_zeros':int((m.area_faces==0).sum()),'actualSTL_zeros':int((stl.area_faces==0).sum()),'components':components,'control_max_error':float(abs(ca-expected).max()),'guarded_samples':int(near.sum()),'not_certificate':['real-arithmetic exact triangle distance','embedding','minimum normal wall','source fidelity','accessories/root/installation','toolpaths/calibration/printability'],'approved':False,'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes())
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=140)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):
 render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('Fan20 complete actual triangles; closest-triangle closure study; UNAPPROVED')
fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
print('Fan20 complete',components,flush=True)
