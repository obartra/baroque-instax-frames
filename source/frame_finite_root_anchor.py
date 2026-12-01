#!/usr/bin/env python3
"""Place a declared finite root in common nominal ink; never chooses anatomy.

The caller supplies actual ordered-layer ink polygons in one coordinate system,
an anatomical permitted-cap domain, and the intended root. No meshes, paths or
printer commands are modified. The output is a geometric placement prospect,
not source connectedness, physical adhesion or support-free approval.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from shapely import intersection_all, wkt
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points


def number(value, name, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite real number.')
    if positive and value <= 0:
        raise ValueError(f'{name} must be positive.')
    return float(value)


def polygon(value, name):
    if (value.geom_type not in ('Polygon', 'MultiPolygon') or value.has_z or value.is_empty
            or not value.is_valid or not math.isfinite(value.area)
            or value.area <= 0
            or not all(math.isfinite(v) for v in value.bounds)):
        raise ValueError(f'{name} must be a nonempty valid finite polygonal area.')


def place_root(*, ink_layers, permitted_cap_domain, desired_xy_mm,
               radius_mm, serialization_guard_mm, circle_vertices=384):
    if not isinstance(ink_layers, dict) or not ink_layers:
        raise ValueError('Named actual-ink polygons are required.')
    for name, area in ink_layers.items():
        if not isinstance(name, str) or not name:
            raise ValueError('Each ink layer needs a nonempty name.')
        polygon(area, name)
    polygon(permitted_cap_domain, 'permitted_cap_domain')
    if not isinstance(desired_xy_mm, (list, tuple)) or len(desired_xy_mm) != 2:
        raise ValueError('desired_xy_mm must contain two explicit coordinates.')
    xy = [number(v, 'desired coordinate') for v in desired_xy_mm]
    radius = number(radius_mm, 'radius_mm', True)
    guard = number(serialization_guard_mm, 'serialization_guard_mm', True)
    if type(circle_vertices) is not int or circle_vertices < 16 or circle_vertices > 4096:
        raise ValueError('circle_vertices must be an integer from16 through4096.')
    # Circumscribed polygon contains the entire nominal circular cap, rather
    # than checking a smaller inscribed approximation or selected points.
    outer_radius = radius / math.cos(math.pi / circle_vertices)
    shrink = outer_radius + guard
    if not math.isfinite(shrink) or shrink <= radius:
        raise ValueError('Finite conservative cap and guard are not representable.')
    common = intersection_all([*ink_layers.values(), permitted_cap_domain])
    feasible = common.buffer(-shrink, quad_segs=96)
    result = {
        'status': 'NO_FEASIBLE_FINITE_ROOT_IN_DECLARED_DOMAIN',
        'desired_xy_mm': xy, 'radius_mm': radius,
        'serialization_guard_mm': guard,
        'circle_vertices': circle_vertices,
        'circumscribed_cap_vertex_radius_mm': outer_radius,
        'common_nominal_ink_and_domain_area_mm2': float(common.area),
        'feasible_center_area_mm2': float(feasible.area),
        'root_xy_mm': None, 'translation_mm': None,
        'per_layer': {},
        'scope': 'Placement within caller-declared nominal ink and anatomy domain only. Full3D source/root continuity, actual candidate native deposition, mechanics and physical adhesion remain required.',
        'print_authorized': False, 'publication_authorized': False,
    }
    if feasible.is_empty:
        return result, feasible, Polygon()
    desired = Point(xy)
    point = desired if feasible.covers(desired) else nearest_points(feasible, desired)[0]
    center = (point.x, point.y)
    cap = Polygon([(center[0] + outer_radius * math.cos(2 * math.pi * i / circle_vertices),
                    center[1] + outer_radius * math.sin(2 * math.pi * i / circle_vertices))
                   for i in range(circle_vertices)])
    rows = {name: {'whole_cap_covered': area.covers(cap),
                   'cap_outside_nominal_ink_mm2': float(cap.difference(area).area)}
            for name, area in ink_layers.items()}
    domain_ok = permitted_cap_domain.covers(cap)
    result.update(root_xy_mm=list(center), translation_mm=float(point.distance(desired)),
                  per_layer=rows, whole_cap_inside_permitted_domain=domain_ok,
                  nominal_cap_area_mm2=float(cap.area))
    if domain_ok and all(row['whole_cap_covered'] for row in rows.values()):
        result['status'] = 'FINITE_CAP_CONTAINED_IN_ALL_DECLARED_NOMINAL_INK'
    else:
        result['status'] = 'PROJECTED_ROOT_FAILED_EXPLICIT_WHOLE_CAP_CHECK'
    return result, feasible, cap


def bind(path):
    return {'path': str(path.resolve()), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(config, output):
    if output.exists():
        raise ValueError('Preserve previous results; choose a new output directory.')
    data = json.loads(config.read_text())
    if data.get('scope') != 'FINITE_ROOT_PLACEMENT_PROSPECT':
        raise ValueError('Explicit placement-prospect scope required.')
    def read(item):
        path = Path(item['path'])
        path = path if path.is_absolute() else config.parent / path
        bound = bind(path)
        if bound['sha256'] != item['sha256']:
            raise ValueError('Stale root input: ' + str(path))
        return wkt.loads(path.read_text()), bound
    ink = {}; bindings = {}
    for item in data['ink_layers']:
        key = item['id']
        if key in ink:
            raise ValueError('Duplicate actual-ink layer ID.')
        ink[key], bindings[key] = read(item)
    domain, domain_binding = read(data['permitted_cap_domain'])
    report, feasible, cap = place_root(ink_layers=ink, permitted_cap_domain=domain,
                                     **data['parameters'])
    output.mkdir(parents=True)
    feasible_path = output / 'FEASIBLE-ROOT-CENTERS.wkt'
    cap_path = output / 'WHOLE-CONSERVATIVE-CAP.wkt'
    feasible_path.write_text(feasible.wkt + '\n'); cap_path.write_text(cap.wkt + '\n')
    report.update(config=bind(config), producer=bind(Path(__file__)),
                  ink_layers=bindings, permitted_cap_domain=domain_binding,
                  feasible_centers=bind(feasible_path), cap=bind(cap_path))
    (output / 'ROOT-PLACEMENT-PROSPECT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.config.resolve(), args.output.resolve()), indent=2))
    except (KeyError, ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
