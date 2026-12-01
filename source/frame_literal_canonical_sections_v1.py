"""Finite section instrument v1: exact-coordinate shared-edge identity.

No welding, rounding, tolerance, area filtering or topology repair. Each exact
unordered coordinate pair uses one sorted orientation and one F64 computation.
Coplanar facets and tangent points are separate, as in the frozen old helper.
This fixes arithmetic cracks only; it cannot certify a mesh is closed.
"""
import numpy as np


def section_triangles(triangles, axis, level):
    triangles = np.asarray(triangles, dtype=np.float64)
    lines, faces, coplanar, tangent = [], [], [], []
    cache = {}
    for fid, t in enumerate(triangles):
        d = t[:, axis] - level
        if np.min(d) > 0 or np.max(d) < 0:
            continue
        if np.all(d == 0):
            coplanar.append(t)
            continue
        pts = [t[j] for j in range(3) if d[j] == 0]
        for j, k in ((0, 1), (1, 2), (2, 0)):
            if (d[j] < 0 < d[k]) or (d[k] < 0 < d[j]):
                key = tuple(sorted((tuple(t[j]), tuple(t[k]))))
                if key not in cache:
                    a, b = np.asarray(key[0]), np.asarray(key[1])
                    da, db = a[axis] - level, b[axis] - level
                    p = a + da / (da - db) * (b - a)
                    # Enforce the exact declared plane, not a weld of XY data.
                    p[axis] = level
                    cache[key] = p
                pts.append(cache[key])
        unique = []
        for p in pts:
            if not any(np.array_equal(p, q) for q in unique):
                unique.append(p)
        if len(unique) == 2:
            lines.append(unique); faces.append(fid)
        elif len(unique) == 1:
            tangent.append(unique[0])
        elif len(unique) > 2:
            raise ValueError('Unexpected noncoplanar triangle intersection')
    return (np.asarray(lines, float).reshape(-1, 2, 3), np.asarray(faces, np.int64),
            np.asarray(coplanar, float).reshape(-1, 3, 3),
            np.asarray(tangent, float).reshape(-1, 3))


def partition(lines, roi):
    """Clip to the explicit window and fully node with its boundary.

    Return all cells and every leftover cut/dangle/invalid edge, without
    classifying leftovers as a physical source defect or silently closing them.
    """
    import shapely
    from shapely.geometry import LineString
    clipped = [LineString(x[:, :2]).intersection(roi) for x in lines]
    noded = shapely.union_all(clipped + [roi.boundary])
    cells, cuts, dangles, invalid = shapely.polygonize_full(np.array([noded], object))
    return cells, cuts, dangles, invalid, noded
