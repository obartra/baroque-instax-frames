"""One-way complete triangle boundary-position certificates.

This does NOT prove solid membership, interior thickness, topology or mechanical
equivalence. A completely filled query can have an identical outer boundary;
the separate positive/negative interior assays must never be replaced by this.
Each accepted complete query triangle lies inside ONE target triangle plus an
axis cube whose Euclidean radius is strictly smaller than the stated bound.
No area, signed volume, orientation or component-size waiver is used.
"""
from fractions import Fraction
from functools import reduce
from math import gcd
import numpy as np


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _integer_vertices(vertices, exponent):
    out = []
    scale = 1 << exponent
    for row in vertices:
        q = []
        for x in row:
            n, d = float(x).as_integer_ratio()
            if scale % d:
                raise ValueError('Common binary denominator does not contain input')
            q.append(n*(scale//d))
        out.append(tuple(q))
    return out


def _tube_planes(triangle, radius_grid):
    """Exact H representation of triangle + axis cube.

    Candidate normals are those of the triangle, cube faces, and every
    triangle-edge/cube-edge cross product. Both signs with exact support values
    describe their Minkowski sum, including the triangular prism's side facets.
    """
    axes = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    edges = [tuple(y-x for x, y in zip(a, b))
             for a, b in zip(triangle, triangle[1:]+triangle[:1])]
    normal = _cross(edges[0], edges[1])
    if not any(normal):
        return None
    normals = set()
    for n in axes + [normal] + [_cross(e, a) for e in edges for a in axes]:
        divisor = reduce(gcd, n)
        if divisor:
            n = tuple(x//divisor for x in n)
            normals.add(n)
            normals.add(tuple(-x for x in n))
    return [(n, max(_dot(n, p) for p in triangle)
             + radius_grid*sum(abs(x) for x in n)) for n in sorted(normals)]


def certify_boundary(query_vertices, query_faces, target_vertices, target_faces, bound):
    """Conservative finite certificate; an unmatched triangle remains unresolved.

    This intentionally does not partition across several target triangles.
    Failure means this sufficient single-tube test could not certify coverage.
    Reversed query winding and degenerate query triangles are fully tested.
    """
    if not isinstance(bound, Fraction) or bound <= 0:
        raise ValueError('A positive exact rational bound is required')
    qv, tv = [np.asarray(x, dtype=np.float64) for x in (query_vertices, target_vertices)]
    qf, tf = [np.asarray(x) for x in (query_faces, target_faces)]
    for v, f in ((qv, qf), (tv, tf)):
        if v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all():
            raise ValueError('Finite Nx3 vertices required')
        if f.ndim != 2 or f.shape[1] != 3 or not np.issubdtype(f.dtype, np.integer):
            raise ValueError('Integer Mx3 triangles required')
        if f.size and (f.min() < 0 or f.max() >= len(v)):
            raise ValueError('Face index out of range')
    exponent = max((float(x).as_integer_ratio()[1].bit_length()-1
                    for v in (qv, tv) for x in v.flat), default=0)
    qi, ti = [_integer_vertices(v, exponent) for v in (qv, tv)]
    radius = bound*(1 << exponent)/2
    target_lo = tv[tf].min(1) if len(tf) else np.empty((0, 3))
    target_hi = tv[tf].max(1) if len(tf) else np.empty((0, 3))
    cache, rows, failures = {}, [], []

    def certificate(ids):
        points = qv[list(ids)]
        lo = np.nextafter(points.min(0)-float(bound), -np.inf)
        hi = np.nextafter(points.max(0)+float(bound), np.inf)
        candidates = np.flatnonzero(np.all(target_hi >= lo, 1) & np.all(target_lo <= hi, 1))
        for j in candidates:
            j = int(j)
            if j not in cache:
                cache[j] = _tube_planes(tuple(ti[int(k)] for k in tf[j]), radius)
            planes = cache[j]
            if planes is None:
                continue
            worst = max(_dot(n, qi[int(k)])-s for n, s in planes for k in ids)
            if worst <= 0:
                return {'target_face_id': j, 'candidate_count': len(candidates),
                        'maximum_support_excess_exact': [str(worst.numerator), str(worst.denominator)],
                        'all_vertices_in_same_convex_tube': True}
        return {'target_face_id': None, 'candidate_count': len(candidates)}

    for i, face in enumerate(qf):
        result = certificate(face)
        rows.append({'query_face_id': i, **result})
        if result['target_face_id'] is None:
            failures.append(i)
    referenced = set(map(int, qf.flat))
    unreferenced = [{'query_vertex_id': i, **certificate([i])}
                    for i in range(len(qv)) if i not in referenced]
    return {'scope': 'Complete boundary-position diagnostic only, NOT volume/membership or functional equivalence.',
            'bound_mm_exact': [str(bound.numerator), str(bound.denominator)],
            'binary_denominator_power2': exponent,
            'cube_half_side_mm_exact': [str((bound/2).numerator), str((bound/2).denominator)],
            'euclidean_radius_squared_upper_bound_exact':
                [str((3*bound*bound/4).numerator), str((3*bound*bound/4).denominator)],
            'complete_face_results': rows, 'uncertified_face_ids': failures,
            'unreferenced_vertices_all': unreferenced,
            'complete_boundary_position_certified': not failures and
                all(x['target_face_id'] is not None for x in unreferenced),
            'solid_interior_or_mechanics_proven': False}
