"""Experimental actual-child-cap root, without an isotropic outward collar.

Keeps v2 immutable. Caller chooses complete source child cap, original anchor,
semantic upper protection and working exclusions; no print approval is implied.
"""
import math
import numpy as np
from manifold3d import Manifold,OpType

def direct_child_cap_root(*,actual_source_cap,root_xy,root_z,root_radius=.4,root_segments=32,triangle_cap=4000):
 if not np.isfinite([*root_xy,root_z,root_radius]).all()or root_radius<=0:raise ValueError('Finite positive dimensions required')
 if str(actual_source_cap.status())!='Error.NoError'or actual_source_cap.is_empty():raise ValueError('Valid whole actual child cap required')
 m=actual_source_cap.to_mesh64();V=np.asarray(m.vert_properties)[:,:3];F=np.asarray(m.tri_verts);T=V[F];cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);down=np.flatnonzero(cross[:,2]<0)
 if not np.isfinite(cross).all()or not 0<len(down)<=triangle_cap:raise ValueError('Invalid/full downward face cap exceeded')
 if root_z>=V[:,2].min():raise ValueError('Full original anchor must be below entire child cap')
 angles=np.arange(root_segments)*2*math.pi/root_segments;root=np.column_stack([root_xy[0]+root_radius*np.cos(angles),root_xy[1]+root_radius*np.sin(angles),np.full(root_segments,root_z)])
 cells=[]
 for fid in down:
  tri=T[fid];upper=tri.copy();upper[:,2]+=.0001
  c=Manifold.hull_points(np.array(np.vstack([root,tri,upper]),copy=True,order='C'))
  if str(c.status())!='Error.NoError'or c.is_empty():raise ValueError('Complete target-triangle cell failed')
  cells.append(c)
 lower=Manifold.batch_boolean(cells,OpType.Add);body=lower+actual_source_cap
 if str(body.status())!='Error.NoError':raise ValueError('Direct child root union failed')
 return body,dict(method='Every whole actual-child-cap downward triangle directly joined to unchanged finite anchor; NO outward Minkowski collar',root_xy_mm=list(root_xy),root_z_mm=root_z,root_radius_mm=root_radius,root_segments=root_segments,actual_cap_bounds_mm=list(actual_source_cap.bounding_box()),actual_downward_target_face_ids=down.tolist(),positive_overlap_mm=.0001,root_polygon= root.tolist())
