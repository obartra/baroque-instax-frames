"""Saved-2D planning for narrow source-connected anatomical return banks.

The caller owns source/ink identity, ornament grouping, actual upper-form and
working exclusions, 3D attachment and appearance. Returned strips are plans,
not printable solids. Existing bank contribution is retained when locating a
cap's proximal point; a new contact need not carry an entire cap alone.
"""
import math
import numpy as np
import shapely
from shapely.ops import nearest_points


def proximal_center(cap, existing_reach, existing_bank, center_domain, *, radius,
                    floor_z, angle_degrees, emit):
    if radius <= 0 or floor_z < 0 or not 0 < angle_degrees < 90:
        raise ValueError('Explicit positive width/angle and nonnegative floor required')
    residual = cap.difference(existing_reach)
    row = {'existing_bank_reach_residual_ref': emit(residual, 'CAP_MINUS_EXISTING_BANK_REACH'),
           'existing_bank_reach_empty': bool(residual.is_empty)}
    if existing_bank.is_empty:
        return dict(row, status='NO_ACTUAL_EXISTING_BANK')
    if residual.is_empty:
        # No new sole is required by this necessary reach test. A later actual
        # return still must meet the owner, not merely cover a 2D footprint.
        p, _ = nearest_points(cap, existing_bank)
        return dict(row, status='EXISTING_BANK_REACH_ONLY', point=list(p.coords[0]))
    r = radius*math.cos(math.pi/128) + floor_z/math.tan(math.radians(angle_degrees))*math.cos(math.pi/512)
    hull = residual.convex_hull
    coords = shapely.get_coordinates(hull)
    feasible = None
    for xy in coords:
        disc = shapely.Point(xy).buffer(r, quad_segs=128)
        feasible = disc if feasible is None else feasible.intersection(disc)
        if feasible.is_empty:
            return dict(row, status='NO_SINGLE_PROXIMAL_LOCUS_NOT_GEOMETRIC_IMPOSSIBILITY',
                        feasible_ref=emit(feasible, 'FULL_RESIDUAL_FEASIBLE_LOCUS'))
    row['feasible_ref'] = emit(feasible, 'FULL_RESIDUAL_FEASIBLE_LOCUS')
    inside = feasible.intersection(center_domain)
    row['inside_center_domain_ref'] = emit(inside, 'FEASIBLE_LOCUS_INSIDE_ROUTING_PERMISSION')
    choice = inside if not inside.is_empty else feasible
    p, _ = nearest_points(choice, existing_bank)
    return dict(row, status='PROXIMAL_INSIDE_ROUTING_PERMISSION' if not inside.is_empty
                else 'EXPLICIT_LOCAL_OUTSIDE_PERMISSION_PENDING_APPEARANCE', point=list(p.coords[0]))


def route_group(targets, existing_bank, route_domain, *, radius, center_reserve,
                step, angle_degrees, route_detour_margin_mm, core, emit, on_graph=None,
                center_domain=None, existing_reach_by_floor=None):
    """One shared metric graph per ornament region, actual bank as all seeds.

    A route outside old projection is reported, never silently cropped. Direct
    fallback is an explicit new narrow local strip proposal, not a claim that
    a failed graph proves anatomical impossibility. No disk mass is generated.
    """
    if radius <= 0 or center_reserve < 0 or step <= 0 or route_detour_margin_mm < 0:
        raise ValueError('Positive width/step and nonnegative center reserve required')
    slope = math.tan(math.radians(angle_degrees))
    if center_domain is None:
        center_domain = route_domain.buffer(-(radius+center_reserve), quad_segs=128)
    reach = existing_reach_by_floor if existing_reach_by_floor is not None else {
        h: existing_bank.buffer(h/slope, quad_segs=128)
        for h in sorted({t['floor_z'] for t in targets})}
    placements = []
    for t in targets:
        row = proximal_center(t['cap'], reach[t['floor_z']], existing_bank, center_domain,
                              radius=radius, floor_z=t['floor_z'], angle_degrees=angle_degrees,
                              emit=lambda g,label,c=t['id']:emit(g,label,case=c))
        row['case'] = t['id']; placements.append(row)
    usable = [r for r in placements if 'point' in r]
    if not usable:
        return dict(placements=placements, routes=[], strip=shapely.Polygon(), graph_status='NO_PROXIMAL_POINTS')
    endpoints=[]
    for row in usable:
        p=shapely.Point(row['point']); _,q=nearest_points(p, existing_bank)
        row['nearest_real_bank_point']=list(q.coords[0]);endpoints += [p,q]
    bounds=np.asarray(shapely.union_all([*[t['cap'] for t in targets],*endpoints]).bounds)
    bounds += np.array([-1,-1,1,1])*(radius+center_reserve+2*step+route_detour_margin_mm)
    box=shapely.box(*bounds);local=center_domain.intersection(box)
    localbank=existing_bank.intersection(box)
    # High, nonbinding envelope makes this a planar metric router only.
    graph=core.arrival_graph(local,localbank,[dict(poly=local,top_z=100.,floor_z=100.)],
                             base_z=0.,step=step,bounds=bounds,angle_degrees=angle_degrees)
    if on_graph:on_graph(graph)
    xy=graph['node_XY']; valid=np.flatnonzero(np.isfinite(graph['arrival']))
    routes=[];ribbons=[]
    for row in usable:
        p=shapely.Point(row['point']);near=shapely.Point(row['nearest_real_bank_point'])
        line=shapely.LineString([p,near]);kind='DIRECT_FULL_WIDTH_PERMISSION'
        if not route_domain.covers(line.buffer(radius,quad_segs=32)):
            line=None
            ordered=valid[np.argsort(np.linalg.norm(xy[valid]-np.asarray(row['point']),axis=1),kind='stable')]
            for ni in ordered:
                segment=shapely.LineString([row['point'],xy[ni]])
                if not local.covers(segment):continue
                path=[row['point']];i=int(ni)
                while i>=0:
                    path.append(xy[i].tolist());parent=int(graph['predecessor_node'][i])
                    if parent==-2:
                        path.append(graph['root_XY'][i].tolist());break
                    i=parent
                candidate=shapely.LineString(path)
                # Whole finite path, including its final actual-bank junction.
                if not candidate.is_empty:
                    line=candidate;kind='SHARED_GRAPH_WHOLE_SEGMENT_ROUTE';break
            if line is None:
                line=shapely.LineString([p,near]);kind='EXPLICIT_LOCAL_OUTSIDE_PERMISSION_PENDING_APPEARANCE'
        ribbon=line.buffer(radius,quad_segs=32)
        out=ribbon.difference(route_domain);join=ribbon.intersection(existing_bank)
        row.update(route_kind=kind,route_ref=emit(line,'COMPLETE_PROXIMAL_TO_REAL_BANK_CENTERLINE',case=row['case']),
                   ribbon_ref=emit(ribbon,'WHOLE_NARROW_CONTINUOUS_RETURN_PLAN',case=row['case']),
                   outside_permission_ref=emit(out,'RAW_STRIP_OUTSIDE_ROUTING_PERMISSION',case=row['case']),
                   bank_overlap_ref=emit(join,'ACTUAL_EXISTING_BANK_PLAN_OVERLAP',case=row['case']),
                   length_mm=line.length,strip_area_mm2=ribbon.area,
                   outside_permission_area_mm2=out.area,bank_overlap_area_mm2=join.area,
                   whole_centerline_bank_connected=bool(line.intersects(existing_bank)))
        ribbons.append(ribbon);routes.append(row)
    return dict(placements=placements,routes=routes,strip=shapely.union_all(ribbons),
                graph_status='PLANAR_METRIC_ONLY',bounds=bounds.tolist(),nodes=len(xy))
