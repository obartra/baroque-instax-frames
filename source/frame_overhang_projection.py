"""Rigid triangle projection primitive for a *prospective* shape optimizer.

This is not a mesh repair, a stitched deformation, or a printability test.
Separately projected neighbouring faces generally disagree at shared vertices.
A later constrained global solve must preserve protected anatomy, displacement
bounds and collisions; actual native paths and appearance still require review.

Angles use an outward surface normal and build direction +Z. A downward-facing
surface rising 30 degrees above the bed has normal angle 150 degrees from +Z.
The face-local operation is the minimum rotation of its normal onto that cone,
about its centroid. It preserves all triangle edge lengths and area.

Method context: Jayakody et al., CAD192 (2026),104029,
https://doi.org/10.1016/j.cad.2025.104029. This independent primitive does not
copy or claim equivalence with the authors' complete optimization framework.
"""
from __future__ import annotations

import numpy as np

# Numerical verification bounds, not physical shape/print tolerances. A failed
# invariant rejects the complete operation; these never select/drop small faces.
RELATIVE_RIGID_ERROR = 1e-8
UNIT_NORMAL_ERROR = 1e-8


def project_triangles(triangles, minimum_surface_angle_degrees=30.0):
    """Return projected triangles and a boolean changed-face mask.

    Exact downward normals have multiple equally minimal rotations. Choose
    the azimuth of the longest edge projected onto XY, deterministically.
    Every input face must be finite and nondegenerate; none is discarded.
    Bed-contact/fixed-face exclusions are the caller's explicit responsibility.
    """
    t = np.asarray(triangles, dtype=np.float64)
    a = float(minimum_surface_angle_degrees)
    if t.ndim != 3 or t.shape[1:] != (3, 3) or not len(t):
        raise ValueError('Expected a nonempty (faces,3,3) triangle array.')
    if not np.isfinite(t).all() or not np.isfinite(a) or not 0 < a <= 90:
        raise ValueError('Finite triangles and a surface angle in (0,90] required.')
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    lengths = np.linalg.norm(normal, axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths <= 0):
        raise ValueError('Degenerate/overflowing face; no area cutoff is applied.')
    normal /= lengths[:, None]
    theta = np.deg2rad(180.0 - a)
    cone_z = np.cos(theta)
    if cone_z <= -1.0:
        raise ValueError('Requested cone cannot be resolved in float64.')
    changed = normal[:, 2] < cone_z
    out = t.copy()
    if not changed.any():
        return out, changed

    n = normal[changed]
    active = t[changed]
    xy = n[:, :2].copy()
    xy_len = np.linalg.norm(xy, axis=1)
    poles = xy_len == 0
    if poles.any():
        edges = np.roll(active[poles], -1, axis=1) - active[poles]
        index = np.argmax(np.sum(edges[:, :, :2] ** 2, axis=2), axis=1)
        xy[poles] = edges[np.arange(len(index)), index, :2]
        xy_len[poles] = np.linalg.norm(xy[poles], axis=1)
    if np.any(xy_len <= 0):
        raise ValueError('Cannot choose a finite rotation azimuth.')
    target = np.column_stack((xy / xy_len[:, None] * np.sin(theta),
                              np.full(len(n), cone_z)))
    cross = np.cross(n, target)
    sine = np.linalg.norm(cross, axis=1)
    cosine = np.clip(np.sum(n * target, axis=1), -1.0, 1.0)
    if np.any(sine <= 0):
        raise ValueError('Undefined rotation for a violating face.')
    axis = cross / sine[:, None]
    center = active.mean(axis=1)
    q = active - center[:, None, :]
    rotated = (q * cosine[:, None, None]
               + np.cross(axis[:, None, :], q) * sine[:, None, None]
               + axis[:, None, :] * np.sum(q * axis[:, None, :], axis=2)[:, :, None]
               * (1.0 - cosine[:, None, None]))
    out[changed] = rotated + center[:, None, :]
    if not np.isfinite(out).all():
        raise ValueError('Nonfinite projected geometry.')
    # Finite arithmetic can still erase a very thin face after translation.
    # Reject a collapsed result explicitly; never silently drop such a face.
    output_cross = np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0])
    output_area2 = np.linalg.norm(output_cross, axis=1)
    if not np.isfinite(output_area2).all() or np.any(output_area2 <= 0):
        raise ValueError('Projected face collapsed or overflowed in floating-point arithmetic.')
    input_edges = np.linalg.norm(np.roll(t, -1, axis=1) - t, axis=2)
    output_edges = np.linalg.norm(np.roll(out, -1, axis=1) - out, axis=2)
    if (not np.allclose(output_edges, input_edges, rtol=RELATIVE_RIGID_ERROR, atol=0)
            or not np.allclose(output_area2, lengths, rtol=RELATIVE_RIGID_ERROR, atol=0)):
        raise ValueError('Rigid invariants cannot be resolved for this input in float64.')
    # Sum displacements, rather than subtracting two rounded large centroids.
    # This exposes common translation error even when both centroid calculations
    # would round to the same huge coordinate.
    centroid_shift = np.abs(np.sum(out - t, axis=1)) / 3.0
    if np.any(centroid_shift > input_edges.max(axis=1)[:, None] * RELATIVE_RIGID_ERROR):
        raise ValueError('Centroid preservation cannot be resolved for this input in float64.')
    expected_normals = normal.copy()
    expected_normals[changed] = target
    actual_normals = output_cross / output_area2[:, None]
    if (np.max(np.linalg.norm(actual_normals - expected_normals, axis=1)) > UNIT_NORMAL_ERROR
            or np.any(actual_normals[:, 2] < cone_z - UNIT_NORMAL_ERROR)):
        raise ValueError('Projected normal/cone cannot be resolved for this input in float64.')
    return out, changed
