"""Experimental source-cap-owned permanent belly, not a support generator.

The caller owns anatomy, existing printed anchors and all working exclusions.
This primitive never imports a complete frame or chooses an attachment site.
"""
import math
import numpy as np
from manifold3d import Manifold, OpType


def construct(*, actual_source_cap, root_xy, root_z, cap_floor_z,
              root_radius=.4, return_radius=.4, return_depth=.08,
              root_segments=32, return_segments=32, triangle_cap=4000):
    values=[*root_xy,root_z,cap_floor_z,root_radius,return_radius,return_depth]
    if not np.isfinite(values).all() or min(root_radius,return_radius,return_depth)<=0:
        raise ValueError('Finite positive local dimensions required')
    if str(actual_source_cap.status())!='Error.NoError' or actual_source_cap.is_empty():
        raise ValueError('A valid nonempty actual 3D source cap is required')
    lower_z=cap_floor_z-return_depth
    if root_z>=lower_z:raise ValueError('Existing anchor must lie below the whole return')
    # The apex is zero; every upper source point remains at or below its
    # original height.  This return is additive, never a flattened source cap.
    cone=Manifold.cylinder(return_depth,return_radius,0,return_segments).translate([0,0,-return_depth])
    returned=actual_source_cap.minkowski_sum(cone)
    if str(returned.status())!='Error.NoError':raise ValueError('Local return failed')
    actual_lower_z=float(returned.bounding_box()[2])
    if root_z>=actual_lower_z:raise ValueError('Actual return does not rise above its existing anchor')
    lower_z=actual_lower_z
    # Every actual downward boundary triangle, including separate/unequal
    # basal levels, supplies a whole target. No 2D slice/grid round-trip.
    actual=returned.to_mesh64()
    v=np.asarray(actual.vert_properties)[:,:3];f=np.asarray(actual.tri_verts)
    tri=v[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    if not np.isfinite(cross).all():raise ValueError('Nonfinite returned faces')
    face_ids=np.flatnonzero(cross[:,2]<0);bottom=f[face_ids]
    if not len(bottom) or len(bottom)>triangle_cap:
        raise ValueError('Finite whole return triangulation cap exceeded/empty: '+str(len(bottom)))
    angles=np.arange(root_segments)*2*math.pi/root_segments
    root=np.column_stack([root_xy[0]+root_radius*np.cos(angles),root_xy[1]+root_radius*np.sin(angles),np.full(root_segments,root_z)])
    # Positive overlap with the actual return, not a zero-thickness interface.
    cells=[]
    for ids in bottom:
        target=v[ids].copy();target[:,2]+=.0001
        m=Manifold.hull_points(np.array(np.vstack([root,v[ids],target]),copy=True,order='C'))
        if str(m.status())!='Error.NoError' or m.is_empty():raise ValueError('Whole triangular ruled cell failed')
        cells.append(m)
    lower=Manifold.batch_boolean(cells,OpType.Add)
    belly=lower+returned
    if str(belly.status())!='Error.NoError':raise ValueError('Local belly union failed')
    return belly,lower,returned,dict(root_z=root_z,return_bottom_z=lower_z,
        source_cap_top_z=float(actual_source_cap.bounding_box()[5]),root_polygon_segments=root_segments,
        root_minimum_caliper_mm=2*root_radius*math.cos(math.pi/root_segments),
        return_radius_mm=return_radius,return_depth_mm=return_depth,
        complete_downward_return_triangles=len(bottom),actual_downward_return_face_ids=face_ids.tolist(),positive_overlap_mm=.0001,
        scope='Construction only: full 3D roots, facets, protected surfaces and exclusions remain caller checks.')
