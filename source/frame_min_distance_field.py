"""Prune triangle-distance work after independent min-field terms are known.

The caller supplies the same BVH and exact distance primitives as its reference.
No guard triangle, field term, grid node, geometry or eligibility is changed.
"""
import math
import numpy as np
from numba import njit


def evaluator(triangles, bvh, bbox_d2, triangle_d2, clip_distance=4.0):
    triangles = np.asarray(triangles, dtype=np.float64)
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not len(triangles):
        raise ValueError('Nonempty complete triangle array required')
    if not np.isfinite(triangles).all() or not np.isfinite(clip_distance) or clip_distance <= 0:
        raise ValueError('Finite triangles and positive distance clamp required')
    lo, hi, child, _, ids = bvh(triangles.min(1), triangles.max(1))
    coordinate_scale = max(1., float(np.max(np.abs(triangles))))
    clip_squared = clip_distance * clip_distance

    @njit(cache=False)
    def evaluate(points, independent_min, margin):
        if points.ndim != 2 or points.shape[1] != 3 or len(points) != len(independent_min):
            raise ValueError('One independent scalar per3D point required')
        if not math.isfinite(margin) or margin < 0:
            raise ValueError('Finite nonnegative surface margin required')
        values = np.empty(len(points), dtype=np.float64)
        # visited nodes, tested triangles, min-term-pruned nodes, direct answers
        counts = np.zeros(4, dtype=np.int64)
        for index in range(len(points)):
            point = points[index]
            known = independent_min[index]
            if not (math.isfinite(point[0]) and math.isfinite(point[1]) and
                    math.isfinite(point[2]) and math.isfinite(known)):
                raise ValueError('Nonfinite point/independent field term')
            if known <= -margin:
                values[index] = known
                counts[3] += 1
                continue
            best = clip_squared
            stack = np.empty(128, dtype=np.int64)
            stack[0] = 0
            size = 1
            # Conservative roundoff enclosure affects pruning only, never values.
            scale = max(coordinate_scale, abs(point[0]), abs(point[1]), abs(point[2]),
                        abs(known), abs(margin), clip_distance)
            rounding = 128 * np.finfo(np.float64).eps * scale
            while size:
                size -= 1
                node = stack[size]
                counts[0] += 1
                lower_squared = bbox_d2(point, lo[node], hi[node])
                if lower_squared > best:
                    continue  # Same pruning as the unchanged reference distance.
                # If this node cannot lower the final min, its exact distance is
                # immaterial. Keep the original 4mm best/clamp for final values.
                if math.sqrt(lower_squared) - margin - rounding > known:
                    counts[2] += 1
                    continue
                left, right, first, last = child[node]
                if left < 0:
                    for k in range(first, last):
                        triangle = triangles[ids[k]]
                        best = min(best, triangle_d2(point, triangle[0], triangle[1], triangle[2]))
                        counts[1] += 1
                else:
                    stack[size], stack[size + 1] = left, right
                    size += 2
            surface = math.sqrt(best) - margin
            # np.minimum(reference_surface, known) takes the latter on ties,
            # including signed zero. Preserve that reference field convention.
            values[index] = surface if surface < known else known
        return values, counts

    return evaluate
