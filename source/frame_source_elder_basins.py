"""Read-only lower-star elder basins on complete literal triangle graphs.

Target selection, anatomical ownership, orientation, solid rooting, sheet order,
equal-height plateau checks and manufacturing remain caller responsibilities.
This module never changes or discards source triangles.
"""
import numpy as np


def elder_basins(vertices, faces, targets):
    vertices = np.asarray(vertices)
    faces = np.asarray(faces, dtype=np.int64)
    targets = np.asarray(targets, dtype=np.int64)
    if vertices.ndim != 2 or vertices.shape[1] != 3 or not np.isfinite(vertices).all():
        raise ValueError('Finite literal Nx3 vertices required')
    if faces.ndim != 2 or faces.shape[1] != 3 or (faces < 0).any() or (faces >= len(vertices)).any():
        raise ValueError('Literal triangle indices required')
    if (targets < 0).any() or (targets >= len(vertices)).any() or len(np.unique(targets)) != len(targets):
        raise ValueError('Unique existing target IDs required')
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    heights = np.maximum(vertices[edges[:, 0], 2], vertices[edges[:, 1], 2])
    order = np.argsort(heights, kind='stable')
    n = len(vertices)
    parent = np.arange(n)
    size = np.ones(n, dtype=np.int64)
    low = vertices[:, 2].copy()
    head = np.arange(n)
    tail = np.arange(n)
    following = np.full(n, -1, dtype=np.int64)
    found = {}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = int(parent[i])
        return i

    def members(i):
        result = []
        i = int(head[i])
        while i >= 0:
            result.append(i)
            i = int(following[i])
        return np.asarray(result, dtype=np.int64)

    for edge_id in order:
        a, b = map(int, edges[edge_id])
        ra, rb = find(a), find(b)
        if ra == rb:
            continue
        for target in targets:
            target = int(target)
            if target in found:
                continue
            root = find(target)
            other = rb if root == ra else ra if root == rb else -1
            if other >= 0 and low[other] < vertices[target, 2]:
                ids = members(root)
                found[target] = {
                    'minimum_vertex_id': target,
                    'spill_height_mm': float(heights[edge_id]),
                    'spill_edge_vertex_ids': [a, b],
                    'complete_basin_vertex_ids': ids,
                    'all_incident_face_ids': np.flatnonzero(np.any(np.isin(faces, ids), axis=1)),
                }
        if size[ra] < size[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        size[ra] += size[rb]
        low[ra] = min(low[ra], low[rb])
        following[tail[ra]] = head[rb]
        tail[ra] = tail[rb]
        if len(found) == len(targets):
            break
    return found, sorted(set(map(int, targets)) - set(found))
