"""Audit a finite sampled scalar domain and close one open upper boundary.

This changes only the computational exterior, never selects anatomy or repairs
mesh faces. Positive field means interior. Callers still certify complete MC
cells, topology and their object-specific exclusion guards.
"""
from __future__ import annotations
import numpy as np


def audit_boundaries(field, axes):
    a = np.asarray(field)
    if a.ndim != 3 or len(axes) != 3 or not np.isfinite(a).all():
        raise ValueError('finite three-dimensional field and three axes required')
    for j, axis in enumerate(axes):
        q = np.asarray(axis)
        if q.ndim != 1 or len(q) != a.shape[j] or len(q) < 2 or not np.isfinite(q).all() or not (np.diff(q) > 0).all():
            raise ValueError('finite increasing axes must match all field dimensions')
    rows = []
    for j in range(3):
        for endpoint in (0, -1):
            q = np.take(a, endpoint, axis=j)
            rows.append(dict(axis='XYZ'[j], side='MIN' if endpoint == 0 else 'MAX',
                             coordinate_mm=float(axes[j][endpoint]), nodes=int(q.size),
                             positive_nodes=int((q > 0).sum()), zero_nodes=int((q == 0).sum()),
                             negative_nodes=int((q < 0).sum()), minimum=float(q.min()), maximum=float(q.max())))
    return rows


def append_negative_upper_plane(field, axes, *, pitch, occupied_bounds):
    """Return one float32 negative top plane, preserving every old node bitwise.

    All other five boundaries must already be strictly negative. The old upper
    plane (therefore every changed cell) must lie strictly ABOVE complete actual
    object/protected bounds. No geometric tolerance or shell margin is invented
    here; the caller's complete-cell guard certificate remains mandatory.
    """
    a = np.asarray(field)
    if a.dtype != np.float32:
        raise ValueError('float32 source field required; no implicit conversion')
    if not np.isfinite(pitch) or pitch <= 0:
        raise ValueError('positive finite declared pitch required')
    bounds = np.asarray(occupied_bounds, dtype=np.float64)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all() or not (bounds[1] >= bounds[0]).all():
        raise ValueError('complete finite occupied min/max bounds required')
    before = audit_boundaries(a, axes)
    if any(row['maximum'] >= 0 for row in before[:-1]):
        raise ValueError('another domain boundary is not strictly negative; upper-only closure refused')
    if before[-1]['positive_nodes'] == 0:
        raise ValueError('upper boundary has no positive interior to close')
    old_top = float(axes[2][-1])
    if not old_top > float(bounds[1, 2]):
        raise ValueError('closure cells intersect or touch occupied object/protected bounds')
    value = np.float32(-pitch)
    if not np.isfinite(value) or not value < 0:
        raise ValueError('strict negative float32 plane value required')
    out = np.concatenate((a, np.full((*a.shape[:2], 1), value, dtype=np.float32)), axis=2)
    if not np.array_equal(out[:, :, :-1].view(np.uint32), a.view(np.uint32)):
        raise AssertionError('original field nodes changed')
    new_axes = [np.array(axis, copy=True) for axis in axes]
    new_axes[2] = np.r_[new_axes[2], old_top + pitch]
    after = audit_boundaries(out, new_axes)
    if any(row['maximum'] >= 0 for row in after):
        raise AssertionError('closed domain still touches exterior boundary')
    return out, new_axes, dict(original_shape=list(a.shape), new_shape=list(out.shape),
                              all_original_nodes_bitexact=True, appended_planes=1,
                              new_plane_Z_mm=float(new_axes[2][-1]),
                              new_plane_value_float32=float(value), changed_cell_minimum_Z_mm=old_top,
                              occupied_maximum_Z_mm=float(bounds[1, 2]),
                              minimum_clearance_mm=old_top-float(bounds[1, 2]),
                              boundaries_before=before, boundaries_after=after)
