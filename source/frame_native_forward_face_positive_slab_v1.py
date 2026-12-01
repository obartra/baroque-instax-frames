"""Actual-HEIGHT prism subset in front of a physical stock side plane.

Unlike the above-stock slab premise, this uses a strict X/Y forward-face
inequality. No source mesh, bounding box, convex hull of a course, or MID plane
is substituted for the retained native ink. Caller must bind actual ink/HEIGHT,
camera, installed stock pose and this producer before using the result.
"""
import math

import numpy as np
import shapely
from frame_native_full_slab_film_mask import directed_sweep
from frame_native_left35_local_face_positive_mid_v1 import axis_subset
from frame_native_oblique_film_mask import project_plane


def project_forward_face_slab(ink, bottom, top, axis, coordinate, eye, u, v,
                              margin=1e-6):
    if type(axis) is not int or axis not in (0, 1):
        raise ValueError('Physical forward X/Y face required.')
    eye, u, v = (np.asarray(q, dtype=float) for q in (eye, u, v))
    if (any(q.shape != (3,) or not np.isfinite(q).all() for q in (eye, u, v))
            or not np.allclose(np.stack([eye, u, v]) @ np.stack([eye, u, v]).T,
                               np.eye(3), rtol=0, atol=1e-12)):
        raise ValueError('Qualified orthonormal camera required.')
    if not all(math.isfinite(z) for z in (bottom, top)) or not bottom < top:
        raise ValueError('Full finite actual HEIGHT interval required.')
    if not ink.is_valid:
        raise ValueError('Invalid original native ink; no repair.')
    selected = axis_subset(ink, axis, coordinate, eye[axis], margin)
    result = dict(selected=selected, raw_affine=None, projected=None,
                  bottom_installed_mm=bottom, top_installed_mm=top,
                  minimum_actual_depth_margin_mm=None,
                  disposition='EMPTY_FORWARD_FACE_NATIVE_SUBSET')
    if selected.is_empty:
        return result
    # At fixed U,V the stock side plane has depth
    # (coordinate-u[axis]*U-v[axis]*V)/eye[axis]. The difference from
    # an actual prism point's depth is (point[axis]-coordinate)/eye[axis],
    # independent of its Z. Convex combinations keep the same strict sign.
    coords = shapely.get_coordinates(selected)
    depth = (coords[:, axis] - coordinate) / eye[axis]
    if not len(depth) or not np.isfinite(depth).all() or not np.all(depth > 0):
        raise ValueError('Native subset is not strictly ahead of stock side.')
    result['minimum_actual_depth_margin_mm'] = float(depth.min())
    affine = project_plane(selected, bottom, u, v)
    result['raw_affine'] = affine
    if not selected.is_valid or not affine.is_valid:
        result['disposition'] = 'INVALID_RAW_FACE_SUBSET_OR_AFFINE_STOP'
        return result
    try:
        projected = directed_sweep(affine, [(top-bottom)*u[2], (top-bottom)*v[2]])
    except ValueError as error:
        # Return the raw selected/affine geometry so a writer can preserve it
        # before stopping the whole diagnostic. This is never a valid omission.
        result['disposition'] = 'UNSUPPORTED_RAW_FACE_HEIGHT_SWEEP_STOP'
        result['error'] = str(error)
        return result
    result['projected'] = projected
    if not projected.is_valid:
        result['disposition'] = 'INVALID_RAW_FACE_HEIGHT_SWEEP_STOP'
        return result
    result['disposition'] = 'VALID_ACTUAL_HEIGHT_FORWARD_FACE_PRISM'
    return result
