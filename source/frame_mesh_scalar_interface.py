"""Complete transverse scalar interfaces inside an existing triangle surface.

This primitive does not select anatomy, repair meshes, build solids, or prove a
curve is a single-valued cap. Shared input vertices carry explicit scalar values;
each crossing is interpolated once on its source edge. Zeros/open graphs remain
reported failures, rather than vertices/faces being snapped, welded or dropped.
"""
import numpy as np


def extract_interface(vertices, faces, scalar):
    v = np.asarray(vertices, dtype=np.float64)
    f = np.asarray(faces, dtype=np.int64)
    s = np.asarray(scalar, dtype=np.float64)
    if (v.ndim != 2 or v.shape[1] != 3 or f.ndim != 2 or f.shape[1] != 3
            or s.shape != (len(v),) or not len(f) or not np.isfinite(v).all()
            or not np.isfinite(s).all() or f.min() < 0 or f.max() >= len(v)):
        raise ValueError('Complete finite V[n,3], F[m,3], scalar[n] required')
    ts = s[f]
    negative = ts < 0
    crossed_ids = np.flatnonzero(negative.any(1) & ~negative.all(1))
    zero_ids = np.flatnonzero(np.any(ts == 0, axis=1))
    cf = f[crossed_ids]
    edges = np.concatenate([cf[:, [0, 1]], cf[:, [1, 2]], cf[:, [2, 0]]])
    edges.sort(axis=1)
    edges = np.unique(edges, axis=0)
    edges = edges[(s[edges[:, 0]] < 0) != (s[edges[:, 1]] < 0)]
    w = s[edges[:, 0]] / (s[edges[:, 0]] - s[edges[:, 1]])
    points = v[edges[:, 0]] + w[:, None] * (v[edges[:, 1]] - v[edges[:, 0]])
    edge_index = {tuple(edge): i for i, edge in enumerate(edges)}
    segments, bad_ids = [], []
    for face_id, face in zip(crossed_ids, cf):
        js = [edge_index[tuple(sorted((int(face[i]), int(face[j]))))]
              for i, j in [(0, 1), (1, 2), (2, 0)]
              if (s[face[i]] < 0) != (s[face[j]] < 0)]
        if len(js) != 2:
            bad_ids.append(int(face_id))
        else:
            segments.append(js)
    segments = np.asarray(segments, dtype=np.int64).reshape(-1, 2)
    adjacent = [[] for _ in points]
    for i, j in segments:
        adjacent[i].append(int(j))
        adjacent[j].append(int(i))
    degree = np.asarray([len(row) for row in adjacent], dtype=np.int64)
    loops, seen = [], set()
    if not bad_ids and np.all(degree == 2) and not len(zero_ids):
        for start in range(len(points)):
            if start in seen:
                continue
            row, previous, node = [], -1, start
            while node not in seen:
                seen.add(node)
                row.append(node)
                neighbors = adjacent[node]
                following = neighbors[0] if neighbors[0] != previous else neighbors[1]
                previous, node = node, following
            if node != start:
                bad_ids.append(start)
                break
            loops.append(np.asarray(row, dtype=np.int64))
    return dict(
        completely_negative_source_face_ids=np.flatnonzero(negative.all(1)),
        completely_positive_source_face_ids=np.flatnonzero((ts > 0).all(1)),
        crossed_source_face_ids=crossed_ids,
        zero_incident_source_face_ids=zero_ids,
        source_edges=edges, points=points, segments=segments, degree=degree,
        bad_source_face_ids=np.asarray(bad_ids, dtype=np.int64), loops=loops,
        closed_transverse_graph=bool(not bad_ids and not len(zero_ids)
                                     and np.all(degree == 2)))
