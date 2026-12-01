"""Conforming PL triangulation with immutable original polygon boundary edges.

The Portrait H1 failure inserted a rounded boundary midpoint outside D, losing
four intended triangles. This cause-specific correction bisects only interior
edges; it does not move the polygon, nudge a point, change a width or relax
membership. The actual boundary triangle diameter may exceed the interior
target and is returned explicitly. No jobs or geometry run at import.
"""
import numpy as np
import shapely as s


def triangulate(domain, interior_max_edge):
    raw = np.asarray([np.asarray(p.exterior.coords)[:3]
                      for p in s.get_parts(s.constrained_delaunay_triangles(domain))
                      if p.geom_type == 'Polygon'])
    if not len(raw):
        raise ValueError('No positive input domain triangles; retain raw domain')
    xy, inv = np.unique(raw.reshape(-1, 2), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    original_boundary = None
    steps = []
    for iteration in range(30):
        ee = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
        edges, counts = np.unique(ee, axis=0, return_counts=True)
        lengths = np.linalg.norm(xy[edges[:, 0]] - xy[edges[:, 1]], axis=1)
        boundary = edges[counts == 1]
        if original_boundary is None:
            original_boundary = xy[boundary].copy()
        long = edges[(counts == 2) & (lengths > interior_max_edge)]
        steps.append(dict(iteration=iteration, vertices=len(xy), triangles=len(tri),
                          selected_long_interior_edges=len(long),
                          retained_original_boundary_edges=len(boundary),
                          maximum_edge_mm=float(lengths.max()),
                          maximum_boundary_edge_mm=float(lengths[counts == 1].max()),
                          multiple_incidence_edges=edges[counts > 2].tolist()))
        if not len(long):
            break
        mids = {tuple(e): len(xy) + i for i, e in enumerate(long)}
        xy = np.concatenate([xy, (xy[long[:, 0]] + xy[long[:, 1]]) / 2])
        new = []
        for a, b, c in tri:
            ab = mids.get(tuple(sorted((a, b))))
            bc = mids.get(tuple(sorted((b, c))))
            ca = mids.get(tuple(sorted((c, a))))
            mask = (ab is not None) + 2 * (bc is not None) + 4 * (ca is not None)
            if mask == 0: new.append([a, b, c])
            elif mask == 1: new.extend([[a, ab, c], [ab, b, c]])
            elif mask == 2: new.extend([[b, bc, a], [bc, c, a]])
            elif mask == 4: new.extend([[c, ca, b], [ca, a, b]])
            elif mask == 3: new.extend([[b, bc, ab], [a, ab, c], [ab, bc, c]])
            elif mask == 6: new.extend([[c, ca, bc], [b, bc, a], [bc, ca, a]])
            elif mask == 5: new.extend([[a, ab, ca], [c, ca, b], [ca, ab, b]])
            elif mask == 7: new.extend([[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]])
        tri = np.asarray(new, np.int64)
    else:
        raise RuntimeError('Interior refinement unresolved; no alternative grid')
    final_boundary = xy[boundary]
    def keys(a):
        return sorted(tuple(sorted(tuple(map(float, p)) for p in edge)) for edge in a)
    info = dict(steps=steps,
                original_boundary_edges_XY=original_boundary.tolist(),
                final_boundary_edges_XY=final_boundary.tolist(),
                original_boundary_edges_exactly_retained=keys(original_boundary) == keys(final_boundary),
                all_literal_node_membership=np.asarray(s.covers(domain, s.points(xy))).tolist(),
                interior_max_edge_target_mm=interior_max_edge,
                actual_max_triangle_diameter_mm=float(lengths.max()),
                actual_max_boundary_edge_mm=float(lengths[counts == 1].max()),
                limit='Interior target only; boundary diameter is not silently held to old global bound. No nudging, tolerance, source/domain/width change.')
    return xy, tri, info
