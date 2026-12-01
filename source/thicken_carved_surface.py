"""Geometric distance-field membrane closure, not image-derived relief.

Union of balls sampled on an authored middle surface. This creates a solid
neighborhood even where independently offset skins would intersect. Sampling
and voxel resolution are explicit artist-master approximation parameters,
not claims of physical printability or exact surface tolerance.
"""
import numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

def distance_skin(surface,thickness=.4,pitch=.045,surface_step=.035):
 # Subdivide until every triangle edge meets the recorded spatial sampling.
 sampled=surface.copy()
 for _ in range(9):
  if np.max(sampled.edges_unique_length)<surface_step:break
  v,f=tm.remesh.subdivide_to_size(sampled.vertices,sampled.faces,max_edge=surface_step,max_iter=6)
  sampled=tm.Trimesh(v,f,process=False);break
 points=sampled.vertices;tree=cKDTree(points)
 lo=points.min(axis=0)-thickness;hi=points.max(axis=0)+thickness;axes=[np.arange(a,b+pitch,pitch) for a,b in zip(lo,hi)]
 field=np.empty(tuple(map(len,axes)),dtype=np.float32)
 yz=np.stack(np.meshgrid(axes[1],axes[2],indexing='ij'),axis=-1).reshape(-1,2)
 for i,x in enumerate(axes[0]):
  xyz=np.c_[np.full(len(yz),x),yz];dist,_=tree.query(xyz,workers=4);field[i]=dist.reshape(len(axes[1]),len(axes[2]))-thickness/2
 # Condition near-zero grid samples before extraction. Submicron distances to
 # a grid corner otherwise create edges that collapse when absolute world
 # coordinates are serialized to float32 STL. Signs/voxel occupancy are fixed;
 # no cavity/component is removed and no art tolerance is widened.
 occupancy=field<0;guard=.0001;near=abs(field)<guard;changed=int(near.sum());field[near]=np.where(field[near]<0,-guard,guard);assert np.array_equal(occupancy,field<0)
 vertices,faces,normals,values=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False)
 mesh=tm.Trimesh(vertices+lo,faces,process=True)
 # Marching cubes orients internal void shells opposite the outside surface.
 # Trimesh's default multibody=True inference would wrongly flip each enclosed
 # negative cavity outward. Keep the field's solid/void orientation intact.
 mesh.fix_normals(multibody=False);assert mesh.is_volume
 return mesh,{'construction':'Union-of-balls distance neighborhood of exact authored middle-surface samples; not offset face intersections','nominal_skin_mm':thickness,'voxel_pitch_mm':pitch,'max_sampling_edge_mm':float(sampled.edges_unique_length.max()),'sample_count':len(points),'distance_samples_are_not_exact_nearest_triangle_distances':True,'cavity_orientation':'Marching-cubes solid/void winding retained; global normal fix only, not positive orientation per nested shell','numerical_grid_zero_guard_mm':guard,'guarded_grid_samples':changed,'guard_preserves_all_grid_sample_inside_outside_signs':True,'guard_is_not_an_art_or_physical_acceptance_tolerance':True,'physical_calibration':False}
