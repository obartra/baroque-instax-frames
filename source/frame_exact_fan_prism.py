"""Candidate exact-coordinate prism adapter; no mesh processing or geometric repair.

Triangulated faces retain every ordered input coordinate and every input face.
Only integer vertex ownership changes. Face-corner fans are joined across
two-sided exact geometric edges; point-touching boundary fans remain distinct.
"""
import numpy as np

def edge_groups(faces):
    directed = np.stack([faces[:, [0,1]], faces[:, [1,2]], faces[:, [2,0]]], axis=1).reshape(-1,2)
    ordered = np.sort(directed, axis=1)
    unique, inverse, counts = np.unique(ordered, axis=0, return_inverse=True, return_counts=True)
    return directed, unique, inverse, counts

def exact_fan_triangulation(vertices, faces):
    v = np.asarray(vertices, dtype=np.float64)
    input_f = np.asarray(faces)
    if not np.issubdtype(input_f.dtype,np.integer):raise ValueError('Explicit integer face array required')
    f = np.asarray(input_f, dtype=np.int64)
    if v.ndim != 2 or v.shape[1] != 2 or f.ndim != 2 or f.shape[1] != 3:
        raise ValueError('Expected XY vertices and integer triangles')
    if not np.isfinite(v).all() or (f < 0).any() or (f >= len(v)).any():
        raise ValueError('Invalid array boundary')
    xy, old_to_exact = np.unique(v, axis=0, return_inverse=True)
    gf = old_to_exact[f]
    if np.any(np.diff(np.sort(gf,axis=1),axis=1)==0):
        raise ValueError('Repeated exact coordinate in input triangle; retained input needs separate diagnosis')
    directed, unique, inverse, counts = edge_groups(gf)
    if not np.isin(counts,[1,2]).all():
        raise ValueError('More than two triangles on an exact geometric edge')
    parent = np.arange(f.size, dtype=np.int64)
    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = int(parent[a])
        return a
    def join(a,b):
        a,b=root(a),root(b)
        if a != b: parent[max(a,b)] = min(a,b)
    order=np.argsort(inverse,kind='stable'); starts=np.r_[0,np.cumsum(counts)]
    for group in np.flatnonzero(counts==2):
        e0,e1=order[starts[group]:starts[group+1]]
        if not np.array_equal(directed[e0],directed[e1][::-1]):
            raise ValueError('Interior edge does not have opposite winding')
        face0,slot0=divmod(int(e0),3);face1,slot1=divmod(int(e1),3)
        join(face0*3+slot0,face1*3+(slot1+1)%3)
        join(face0*3+(slot0+1)%3,face1*3+slot1)
    roots=np.array([root(i) for i in range(f.size)],dtype=np.int64)
    ids,first,corners=np.unique(roots,return_index=True,return_inverse=True)
    fv=xy[gf.reshape(-1)[first]]; ff=corners.reshape(-1,3)
    if not np.array_equal(fv[ff],v[f]):
        raise ValueError('Coordinate or face preservation failed')
    de,ue,iv,ct=edge_groups(ff)
    if not np.isin(ct,[1,2]).all():raise ValueError('Nonmanifold fan edge')
    boundary=de[ct[iv]==1]
    _,degree=np.unique(boundary,return_counts=True)
    if not np.all(degree==2):raise ValueError('Boundary fan is not a cycle')
    return fv,ff,boundary,{'source_coordinate_groups':len(xy),'fan_vertices':len(fv),'input_faces':len(f),'output_faces':len(ff),'boundary_edges':len(boundary),'preserves_every_ordered_triangle_coordinate':True,'coordinate_changes':0,'faces_deleted':0,'epsilon':None,'polygon_operations':[]}

def extrude_exact_triangulation(vertices,faces,z,height):
    if not np.isfinite([z,height]).all() or height<=0:raise ValueError('Finite positive prism height required')
    v,f,boundary,metadata=exact_fan_triangulation(vertices,faces)
    n=len(v);bottom=np.column_stack([v,np.full(n,z)]);top=np.column_stack([v,np.full(n,z+height)])
    a,b=boundary.T
    sides=np.stack([np.column_stack([a,b,b+n]),np.column_stack([a,b+n,a+n])],axis=1).reshape(-1,3)
    result_v=np.vstack([bottom,top]);result_f=np.vstack([f[:,::-1],f+n,sides]).astype(np.int64)
    return result_v,result_f,{**metadata,'height_mm':height,'bottom_z_mm':z,'top_z_mm':z+height,'top_bottom_share_integer_boundary':True}
