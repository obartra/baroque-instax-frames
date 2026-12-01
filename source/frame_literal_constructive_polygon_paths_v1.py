"""Import-safe extraction of the exercised Portrait constructive seed method.

No jobs execute at import. Callers must use their own bounded-job guard and
retain all returned candidate/visibility/path data. Point routes are diagnostic;
they do not qualify a stock field, complete receiver area or native bearing.

Algorithm exercised by quality/portrait72eaaf-narrow-own-return-route-screen-
2026-11-30/discriminate_validated_bank_seeds.py. This extraction changes only
function boundaries; it has not independently rerun the Portrait geometry.
"""
import math
import numpy as np
import shapely as s
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra


def validated_bank_seeds(B, D):
    """All literal-valid saved bank vertices + positive B∩D representatives."""
    records, seeds, components = [], [], []
    def candidate(point, kind, component=None):
        p = s.Point(point)
        ib, idomain = bool(s.covers(B, p)), bool(s.covers(D, p))
        valid = ib and idomain
        rec = dict(kind=kind, XY=list(point), literal_in_actual_bank=ib,
                   literal_in_own_domain=idomain, accepted=valid,
                   bank_boundary_clearance_mm=B.boundary.distance(p),
                   domain_boundary_clearance_mm=D.boundary.distance(p),
                   component=component)
        if valid:
            rec['accepted_seed_index'] = len(seeds)
            seeds.append(point)
        records.append(rec)
    for p in np.unique(s.get_coordinates(B), axis=0):
        candidate(p.tolist(), 'EXACT_SAVED_ORIGINAL_BANK_BOUNDARY_VERTEX')
    for ci, p in enumerate(s.get_parts(B.intersection(D))):
        rec = dict(index=ci, type=p.geom_type, area_mm2=p.area,
                   length_mm=p.length, bounds=list(p.bounds) if not p.is_empty else [],
                   positive_polygon=p.geom_type == 'Polygon' and p.area > 0)
        if rec['positive_polygon']:
            rp = p.representative_point()
            rec['representative_XY'] = list(rp.coords[0])
            rec['representative_component_boundary_clearance_mm'] = p.boundary.distance(rp)
            candidate(list(rp.coords[0]),
                      'DETERMINISTIC_POSITIVE_BANK_DOMAIN_COMPONENT_REPRESENTATIVE', rec)
        components.append(rec)
    return np.asarray(seeds).reshape(-1, 2), records, components


def visible_cost(points, inside, D, seeds, batch_points=24):
    """All seed costs/whole-segment decisions; never snap or buffer a point."""
    cost = np.linalg.norm(points[:, None] - seeds[None, :], axis=2)
    vis = np.zeros(cost.shape, bool)
    for start in range(0, len(points), batch_points):
        pp = points[start:start + batch_points]
        seg = s.linestrings(np.stack([
            np.broadcast_to(pp[:, None], (len(pp), len(seeds), 2)),
            np.broadcast_to(seeds[None], (len(pp), len(seeds), 2))
        ], axis=2).reshape(-1, 2, 2))
        vis[start:start + len(pp)] = np.asarray(s.covers(D, seg)).reshape(len(pp), len(seeds))
    vis &= inside[:, None]
    c = np.where(vis, cost, np.inf)
    ii = np.argmin(c, axis=1)
    return c[np.arange(len(points)), ii], ii, vis, cost


def build_model(D, B, batch_points=24):
    """Construct literal polygon visibility graph from validated bank seeds.

    Finite distance is a constructive upper bound to whole-bank distance,
    never an exact-optimum or no-path certificate. All D vertices retained.
    """
    s.prepare(D)
    s.prepare(B)
    seeds, seed_records, components = validated_bank_seeds(B, D)
    if not len(seeds):
        raise ValueError('No literally validated bank seed; retain raw inputs')
    nodes = np.unique(s.get_coordinates(D), axis=0)
    nodein = np.asarray(s.covers(D, s.points(nodes)))
    n = len(nodes)
    ns, nsidx, nsvis, nscost = visible_cost(nodes, nodein, D, seeds, batch_points)
    vis = np.zeros((n, n), bool)
    paircost = np.linalg.norm(nodes[:, None] - nodes[None, :], axis=2)
    for start in range(0, n, batch_points):
        pp = nodes[start:start + batch_points]
        seg = s.linestrings(np.stack([
            np.broadcast_to(pp[:, None], (len(pp), n, 2)),
            np.broadcast_to(nodes[None], (len(pp), n, 2))
        ], axis=2).reshape(-1, 2, 2))
        vis[start:start + len(pp)] = np.asarray(s.covers(D, seg)).reshape(len(pp), n)
    vis &= nodein[:, None] & nodein[None, :]
    np.fill_diagonal(vis, False)
    rr, cc = np.nonzero(vis)
    finite = np.flatnonzero(np.isfinite(ns))
    rows = np.r_[rr, np.full(len(finite), n), finite]
    cols = np.r_[cc, finite, np.full(len(finite), n)]
    weights = np.r_[paircost[rr, cc], ns[finite], ns[finite]]
    graph = coo_matrix((weights, (rows, cols)), shape=(n + 1, n + 1)).tocsr()
    dist, pred = dijkstra(graph, directed=True, indices=n, return_predecessors=True)
    return dict(D=D, B=B, domain_nodes=nodes, node_literal_in_D=nodein,
                validated_seed_XY=seeds, seed_records=seed_records,
                bank_domain_components=components,
                node_seed_Euclidean_cost=nscost, all_node_seed_visibility=nsvis,
                node_selected_seed=nsidx, node_direct_seed_distance=ns,
                node_geodesic_distance=dist[:n], node_predecessor=pred[:n],
                all_node_visibility=vis, node_pair_Euclidean_cost=paircost)


def query(model, XY, batch_points=24):
    """All finite query witnesses and all failed/outside/unreached points.

    Returns distances, not a stock mesh or a PL field. No height is imposed;
    callers retain their own physical base/slope/upper-envelope contracts.
    """
    D, B = model['D'], model['B']
    nodes, seeds = model['domain_nodes'], model['validated_seed_XY']
    nodein = model['node_literal_in_D']
    nd, pred, nsidx = (model[k] for k in [
        'node_geodesic_distance', 'node_predecessor', 'node_selected_seed'])
    xy = np.asarray(XY, dtype=float).reshape(-1, 2)
    qin = np.asarray(s.covers(D, s.points(xy)))
    n = len(nodes)
    qd, qseed, qseedvis, qseedcost = visible_cost(xy, qin, D, seeds, batch_points)
    qnodevis = np.zeros((len(xy), n), bool)
    qnodecost = np.linalg.norm(xy[:, None] - nodes[None, :], axis=2)
    for start in range(0, len(xy), batch_points):
        pp = xy[start:start + batch_points]
        seg = s.linestrings(np.stack([
            np.broadcast_to(pp[:, None], (len(pp), n, 2)),
            np.broadcast_to(nodes[None], (len(pp), n, 2))
        ], axis=2).reshape(-1, 2, 2))
        qnodevis[start:start + len(pp)] = np.asarray(s.covers(D, seg)).reshape(len(pp), n)
    qnodevis &= qin[:, None] & nodein[None, :]
    cand = np.where(qnodevis, qnodecost + nd[None, :], np.inf)
    bestnode = np.argmin(cand, axis=1)
    bestcost = cand[np.arange(len(xy)), bestnode]
    use = bestcost < qd
    qd[use] = bestcost[use]
    selected = np.where(use, bestnode, -1)
    points, offsets, pathvalid, rootvalid, rootseed = [], [0], [], [], []
    for i in range(len(xy)):
        line, si = [xy[i]], -1
        if np.isfinite(qd[i]):
            k = int(selected[i])
            if k < 0:
                si = int(qseed[i])
                line.append(seeds[si])
            else:
                seen = set()
                while k != n:
                    assert k >= 0 and k not in seen
                    seen.add(k)
                    line.append(nodes[k])
                    p = int(pred[k])
                    if p == n:
                        si = int(nsidx[k])
                        line.append(seeds[si])
                    k = p
            segs = [s.LineString([a, b]) for a, b in zip(line[:-1], line[1:])
                    if not np.array_equal(a, b)]
            pathvalid.append(bool(qin[i]) and all(bool(s.covers(D, p)) for p in segs))
            rootvalid.append(bool(s.covers(B, s.Point(line[-1]))) and
                             bool(s.covers(D, s.Point(line[-1]))))
        else:
            pathvalid.append(False)
            rootvalid.append(False)
        rootseed.append(si)
        points.extend(line)
        offsets.append(len(points))
    valid = np.isfinite(qd) & np.asarray(pathvalid) & np.asarray(rootvalid)
    return dict(query_XY=xy, query_literal_in_D=qin,
                all_query_seed_cost=qseedcost, all_query_seed_visibility=qseedvis,
                all_query_node_visibility=qnodevis,
                all_query_node_Euclidean_cost=qnodecost,
                query_selected_node=selected, query_selected_direct_seed=qseed,
                query_polygon_path_distance=qd, path_points=np.asarray(points),
                path_offsets=np.asarray(offsets),
                path_every_segment_literal_in_D=np.asarray(pathvalid),
                path_root_literal_in_B_and_D=np.asarray(rootvalid),
                path_root_seed=np.asarray(rootseed), valid_query_path=valid)
