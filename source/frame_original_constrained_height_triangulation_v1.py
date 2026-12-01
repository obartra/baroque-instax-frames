"""One original boundary-conforming triangulation, no mesh density target.

Every polygon boundary is retained by constrained Delaunay. No refinement,
midpoint insertion, nudge, snap, tolerance or convergence loop. The actual
diameters are returned as representation facts, never physical pass/fail.
"""
import numpy as np
import shapely as s


def triangulate(domain):
    raw = np.asarray([np.asarray(p.exterior.coords)[:3]
                      for p in s.get_parts(s.constrained_delaunay_triangles(domain))
                      if p.geom_type == 'Polygon'])
    if not len(raw):
        raise ValueError('No input domain triangles; preserve raw domain')
    xy, inv = np.unique(raw.reshape(-1, 2), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    ee = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    edges, counts = np.unique(ee, axis=0, return_counts=True)
    length = np.linalg.norm(xy[edges[:, 0]] - xy[edges[:, 1]], axis=1)
    boundary = xy[edges[counts == 1]]
    original = []
    for p in s.get_parts(domain):
        if p.geom_type == 'Polygon':
            for ring in [p.exterior, *p.interiors]:
                cs = np.asarray(ring.coords)
                original.extend([a, b] for a, b in zip(cs[:-1], cs[1:]))
    def keys(a):
        return sorted(tuple(sorted(tuple(map(float, p)) for p in edge)) for edge in a)
    return xy, tri, dict(original_boundary_edges_XY=np.asarray(original).tolist(),
                         final_boundary_edges_XY=boundary.tolist(),
                         original_boundary_edges_exactly_retained=keys(original) == keys(boundary),
                         all_literal_node_membership=np.asarray(s.covers(domain, s.points(xy))).tolist(),
                         actual_max_triangle_diameter_mm=float(length.max()),
                         actual_max_boundary_edge_mm=float(length[counts == 1].max()),
                         multiple_incidence_edges=edges[counts > 2].tolist(),
                         refinement_calls=0, inserted_midpoints=0,
                         limit='No density target. Actualdiameter*assumedLipschitzslope is conditional interpolation envelope, not proof for literalvisibilityupperboundfield or physicalprintability.')
