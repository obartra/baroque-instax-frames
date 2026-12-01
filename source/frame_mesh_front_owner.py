"""Finite actual-mesh +Z ownership queries; no sculptural classification.

All supplied faces enter the BVH. Vertical/zero-projection faces remain in the
input, but do not have a transverse +Z-ray intersection. Face probes are finite
witnesses, never a certificate that an entire triangle is visible/occluded.
"""
import numpy as np
from numba import njit


@njit(cache=True)
def _hits(xy, tri, low, high, child, order):
    zs = np.full(len(xy), -np.inf)
    ids = np.full(len(xy), -1, np.int64)
    bary = np.full((len(xy), 3), np.nan)
    for qi in range(len(xy)):
        x, y = xy[qi]
        stack = np.empty(128, np.int64)
        stack[0] = 0
        sp = 1
        while sp:
            sp -= 1
            node = stack[sp]
            if x < low[node, 0] or x > high[node, 0] or y < low[node, 1] or y > high[node, 1] or high[node, 2] < zs[qi]:
                continue
            left, right, start, end = child[node]
            if left < 0:
                for k in range(start, end):
                    fi = order[k]
                    a, b, c = tri[fi]
                    dx1, dy1 = b[0]-a[0], b[1]-a[1]
                    dx2, dy2 = c[0]-a[0], c[1]-a[1]
                    det = dx1*dy2-dy1*dx2
                    if det == 0:
                        continue
                    u = ((x-a[0])*dy2-(y-a[1])*dx2)/det
                    v = (dx1*(y-a[1])-dy1*(x-a[0]))/det
                    # Closed triangle, explicit finite numerical boundary band.
                    if u < -1e-12 or v < -1e-12 or u+v > 1+1e-12:
                        continue
                    z = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    if z > zs[qi] or (z == zs[qi] and (ids[qi] < 0 or fi < ids[qi])):
                        zs[qi], ids[qi] = z, fi
                        bary[qi, 0], bary[qi, 1], bary[qi, 2] = 1-u-v, u, v
            else:
                stack[sp], stack[sp+1] = left, right
                sp += 2
    return zs, ids, bary


class VerticalFrontIndex:
    def __init__(self, vertices, faces, *, bvh_factory):
        vertices = np.asarray(vertices, dtype=np.float64)
        faces = np.asarray(faces, dtype=np.int64)
        if vertices.ndim != 2 or vertices.shape[1] != 3 or faces.ndim != 2 or faces.shape[1] != 3:
            raise ValueError("Expected complete V[n,3], F[m,3]")
        if not np.isfinite(vertices).all() or not len(faces) or faces.min() < 0 or faces.max() >= len(vertices):
            raise ValueError("Invalid complete mesh arrays")
        self.triangles = vertices[faces]
        self.low, self.high, self.child, _, self.order = bvh_factory(self.triangles.min(1), self.triangles.max(1))

    def query_xy(self, xy):
        xy = np.asarray(xy, dtype=np.float64)
        if xy.ndim != 2 or xy.shape[1] != 2 or not np.isfinite(xy).all():
            raise ValueError("Finite XY[n,2] required")
        z, face, bary = _hits(xy, self.triangles, self.low, self.high, self.child, self.order)
        return dict(first_Z=z, first_face_id=face, barycentric=bary)

    def face_probes(self, face_ids):
        ids = np.asarray(face_ids, dtype=np.int64)
        if ids.ndim != 1 or (len(ids) and (ids.min() < 0 or ids.max() >= len(self.triangles))):
            raise ValueError("Explicit existing whole-face IDs required")
        tri = self.triangles[ids]
        points = np.concatenate([tri, tri.mean(1)[:, None, :]], axis=1)
        hit = self.query_xy(points[:, :, :2].reshape(-1, 2))
        return dict(query_face_ids=ids, points=points,
                    first_Z=hit['first_Z'].reshape(-1, 4),
                    first_face_id=hit['first_face_id'].reshape(-1, 4),
                    barycentric=hit['barycentric'].reshape(-1, 4, 3))


def downward_closed_mask(points, xy_ids, z_indices, proposed_cut, protected):
    """Keep only a bottom prefix; one protected node closes all higher nodes.

    Explicit finite sampled column operation, not a solid/ancestry proof. No
    component/row deletion; all input rows retain a corresponding output bit.
    """
    points = np.asarray(points)
    if not (len(points) == len(xy_ids) == len(z_indices) == len(proposed_cut) == len(protected)):
        raise ValueError("Unequal complete column arrays")
    order = np.lexsort((z_indices, xy_ids))
    out = np.zeros(len(points), bool)
    seen = None
    closed = False
    for i in order:
        if seen != xy_ids[i]:
            seen = xy_ids[i]
            closed = False
        closed = closed or bool(protected[i])
        out[i] = bool(proposed_cut[i]) and not closed
    return out
