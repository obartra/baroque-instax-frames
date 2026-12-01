"""Finite JSON diagnostics for actual planar geometry, without approval rules.

Empty contours are meaningful in source/native comparisons.  They have no
bounds or distance, rather than zero bounds/distance or JSON NaN values.
No geometry is repaired, filtered, normalised or replaced by these helpers.
"""
from __future__ import annotations

import hashlib
import math


def _finite(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Nonempty geometry produced a nonfinite diagnostic")
    return result


def planar_geometry_facts(geometry):
    empty = bool(geometry.is_empty)
    return {
        "geometry_type": geometry.geom_type,
        "is_empty": empty,
        "is_valid": bool(geometry.is_valid),
        "wkb_sha256": hashlib.sha256(bytes(geometry.wkb)).hexdigest(),
        "area_mm2": _finite(geometry.area),
        "length_mm": _finite(geometry.length),
        "bounds_mm": None if empty else [_finite(x) for x in geometry.bounds],
        "bounds_unavailable_reason": "empty_geometry" if empty else None,
    }


def planar_distance_facts(left, right):
    empty_inputs = [name for name, item in (("left", left), ("right", right))
                    if item.is_empty]
    return {
        "distance_mm": None if empty_inputs else _finite(left.distance(right)),
        "distance_unavailable_reason": "empty_geometry" if empty_inputs else None,
        "empty_inputs": empty_inputs,
    }
