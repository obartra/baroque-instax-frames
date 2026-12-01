#!/usr/bin/env python3
"""Sweep one declared (outward distance, Z) rail profile around a convex path.

Geometry primitive only. It neither chooses a historical profile nor approves
an existing frame, an attachment arc, a mechanical exclusion or printability.
The path is the inner boundary of the rail; offsets must be nonnegative.
Original profile coordinates are preserved, with closed-ring conventions and
winding normalized explicitly. No coordinate welding or small-feature filter.
"""
import numpy as np
from shapely.geometry import Polygon


def sweep_convex_profile(path_xy, profile_sz):
    q = np.asarray(path_xy, dtype=np.float64)
    p = np.asarray(profile_sz, dtype=np.float64)
    if q.ndim != 2 or q.shape[1] != 2 or p.ndim != 2 or p.shape[1] != 2:
        raise ValueError('Both inputs must be finite Nx2 coordinate rings.')
    if not np.isfinite(q).all() or not np.isfinite(p).all():
        raise ValueError('Nonfinite coordinate.')
    q = q[:-1] if np.array_equal(q[0], q[-1]) else q.copy()
    p = p[:-1] if np.array_equal(p[0], p[-1]) else p.copy()
    if len(q) < 3 or len(p) < 3:
        raise ValueError('Each ring needs at least three distinct vertices.')
    qp, pp = Polygon(q), Polygon(p)
    if not qp.is_valid or not pp.is_valid or qp.area == 0 or pp.area == 0:
        raise ValueError('Invalid or zero-area path/profile; no repair applied.')
    if not qp.exterior.is_ccw:
        q = q[::-1].copy()
    if not pp.exterior.is_ccw:
        p = p[::-1].copy()
    edge = np.roll(q, -1, axis=0) - q
    length = np.linalg.norm(edge, axis=1)
    if np.any(length == 0):
        raise ValueError('Duplicate path vertex.')
    turn = edge[:, 0] * np.roll(edge, -1, axis=0)[:, 1] - edge[:, 1] * np.roll(edge, -1, axis=0)[:, 0]
    if not np.all(turn > 0):
        raise ValueError('Only strictly convex, noncollinear path vertices supported.')
    if np.any(p[:, 0] < 0):
        raise ValueError('Negative rail offsets are outside this primitive scope.')
    pe = np.roll(p, -1, axis=0) - p
    if np.any(np.all(pe == 0, axis=1)):
        raise ValueError('Duplicate profile vertex; no filtering applied.')
    tangent = edge / length[:, None]
    normal = np.column_stack((tangent[:, 1], -tangent[:, 0]))
    previous = np.roll(normal, 1, axis=0)
    denominator = 1 + np.sum(previous * normal, axis=1)
    if np.any(denominator <= 0):
        raise ValueError('Undefined outward miter.')
    miter = (previous + normal) / denominator[:, None]
    xy = q[None, :, :] + p[:, 0, None, None] * miter[None, :, :]
    z = np.broadcast_to(p[:, 1, None, None], (len(p), len(q), 1))
    vertices = np.concatenate((xy, z), axis=2).reshape((-1, 3))
    faces = []
    for j in range(len(p)):
        for i in range(len(q)):
            a = j * len(q) + i
            b = j * len(q) + (i + 1) % len(q)
            c = ((j + 1) % len(p)) * len(q) + (i + 1) % len(q)
            d = ((j + 1) % len(p)) * len(q) + i
            faces.extend(((a, b, c), (a, c, d)))
    faces = np.asarray(faces, dtype=np.uint64)
    # For miter offsets A(s)=A(0)+perimeter*s+C*s^2. Integrating
    # dA/ds over the declared section provides an independent volume identity.
    # C is obtained directly from the corner displacements at unit offset.
    c = Polygon(q + miter).area - qp.area - length.sum()
    pp = Polygon(p)
    expected_volume = pp.area * (length.sum() + 2 * c * pp.centroid.x)
    return vertices, faces, {
        'path_vertices': len(q), 'profile_vertices': len(p),
        'profile_area_mm2': pp.area,
        'profile_bounds_s_z_mm': list(pp.bounds),
        'path_perimeter_mm': float(length.sum()),
        'miter_area_quadratic_coefficient': float(c),
        'independent_expected_volume_mm3': float(expected_volume),
        'normalization': 'Remove exact repeated closing vertex and reverse winding only; no coordinate repair/weld/filter.',
        'scope': 'Strictly convex path, simple nonnegative-offset single profile; no design/fit/native approval.'
    }
