#!/usr/bin/env python3
"""Read-only full-height source-stock/socket locator screen, never approval.

Continuous location domains replace sampled XY grids. The complete 3D void
projection accounts for cavities between the roof's lower and upper planes.
Each connected location domain supplies one witness, not an exhaustive search
for three mutually compatible connectors. Every component and signed residual
is retained. An empty tested orientation does not rule out other orientations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from manifold3d import CrossSection, Manifold, Mesh64

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'studies/frame-renewal/author-toolkit-r06'))
import pair_geometry as g


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def polygonal(cs):
    if cs.is_empty():
        return Polygon()
    parts = []
    for component in cs.decompose():
        loops = [np.asarray(p) for p in component.to_polygons()]
        areas = [abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) -
                            p[:, 1] * np.roll(p[:, 0], -1))) for p in loops]
        outer = int(np.argmax(areas))
        parts.append(Polygon(loops[outer], [p for i, p in enumerate(loops) if i != outer]))
    result = shapely.union_all(parts)
    if not result.is_valid or abs(result.area - cs.area()) > 1e-7:
        raise ValueError('Complete contour/hole conversion mismatch')
    return result


def section(p):
    contours = []
    for part in getattr(p, 'geoms', [p]):
        if part.is_empty:
            continue
        if part.geom_type != 'Polygon':
            raise ValueError('Unexpected nonpolygon; no component filtering permitted')
        part = orient(part, sign=1)
        contours.append(np.asarray(part.exterior.coords)[:-1])
        contours.extend(np.asarray(r.coords)[:-1] for r in part.interiors)
    result = CrossSection(contours)
    if abs(result.area() - p.area) > 1e-7:
        raise ValueError('Input contour/hole conversion mismatch')
    return result


def complete_stock(source, domain, z0, z1):
    slab = section(domain).extrude(z1 - z0).translate([0, 0, z0])
    void = slab - source
    if void.status().name != 'NoError':
        raise ValueError('Full-height void Boolean failed')
    return domain.difference(polygonal(void.project()))


def erode(stock, angle):
    if stock.is_empty:
        return Polygon()
    solid = section(stock).extrude(2.)
    kernel = g.box(4.3, 2.4, .2, -.1).rotate([0, 0, angle])
    result = solid.minkowski_difference(kernel)
    if result.status().name != 'NoError':
        raise ValueError('Roof-domain Minkowski difference failed')
    return polygonal(result.slice(1.))


def describe(m, directory=None, stem=None):
    rows = []
    if m.status().name != 'NoError':
        raise ValueError('Residual Boolean failed: ' + m.status().name)
    for i, component in enumerate(m.decompose()):
        mesh = component.to_mesh64()
        vertices, faces = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        row = {'component': i, 'signed_volume_mm3': component.volume(),
               'faces': len(faces), 'bounds_mm': [vertices.min(0).tolist(), vertices.max(0).tolist()]}
        if directory is not None:
            path = directory / f'{stem}-{i:03d}.npz'
            np.savez_compressed(path, vertices=vertices, faces=faces)
            row['mesh'] = binding(path)
        rows.append(row)
    return {'is_empty': m.is_empty(), 'signed_volume_mm3': m.volume(), 'components': rows}


def controls():
    rectangle = erode(box(-5, -4, 5, 4), 0)
    expected = box(-2.85, -2.8, 2.85, 2.8)
    delta = rectangle.symmetric_difference(expected).area
    empty = erode(box(-1, -1, 1, 1), 0).is_empty
    # This hidden cavity misses BOTH endpoint slices. The complete-volume
    # method must still exclude its entire XY footprint from roof stock.
    outer = box(-5, -4, 5, 4)
    cavity = box(-.5, -.75, .5, .75)
    source = g.box(10, 8, 6, 0) - section(cavity).extrude(.2).translate([0, 0, 4.85])
    actual = complete_stock(source, outer, 4.7, 5.2)
    cavity_delta = actual.symmetric_difference(outer.difference(cavity)).area
    if delta > 1e-7 or not empty or cavity_delta > 1e-7:
        raise ValueError('Known rectangle/empty/hidden-cavity controls failed')
    return {'rectangle_erosion_symmetric_difference_mm2': delta,
            'undersized_stock_is_empty': empty,
            'between_endpoint_planes_cavity_stock_difference_mm2': cavity_delta}


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    data = json.loads(config.read_text())
    if output.exists():
        raise ValueError('Preserve prior runs')
    checks = controls()
    output.mkdir(parents=True)
    profiles, rows = g.profiles(), []
    for case in data['cases']:
        name = case['name']
        if not name or name != Path(name).name:
            raise ValueError('Invalid case name')
        source_path = Path(case['source']['path']).resolve()
        if binding(source_path) != case['source']:
            raise ValueError('Stale source')
        matrix = np.asarray(case['source_to_case_4x4'], float)
        if matrix.shape != (4, 4) or not np.isfinite(matrix).all() or not np.array_equal(matrix[3], [0, 0, 0, 1]):
            raise ValueError('Explicit finite affine matrix required')
        linear = matrix[:3, :3]
        gram = linear.T @ linear
        if np.linalg.det(linear) <= 0 or not np.allclose(gram, np.eye(3) * np.trace(gram) / 3, atol=1e-12, rtol=1e-12):
            raise ValueError('Only proper rigid/uniform poses; no independent axis scaling')
        with np.load(source_path, allow_pickle=False) as mesh:
            vertices = np.einsum('ij,nj->ni', linear, mesh['vertices']) + matrix[:3, 3]
            faces = mesh['faces']
        directory = output / name
        directory.mkdir()
        posed = directory / 'Source-Only-Posed.npz'
        np.savez_compressed(posed, vertices=vertices, faces=faces)
        source = Manifold(Mesh64(np.asarray(vertices, float, order='C'), np.asarray(faces, np.uint64, order='C')))
        if source.status().name != 'NoError':
            raise ValueError('Source rejected')
        lo, hi = vertices.min(0), vertices.max(0)
        # Integer query boundaries enclose the whole source. They are NOT a
        # rounded source footprint: this larger empty query region cancels in
        # domain-minus-void. This avoids quantizing arbitrary bounding-box
        # coordinates merely to form the temporary CrossSection slab.
        domain = box(np.floor(lo[0]) - 1, np.floor(lo[1]) - 1,
                     np.ceil(hi[0]) + 1, np.ceil(hi[1]) + 1)
        stock = complete_stock(source, domain, 4.7, 5.2)
        (directory / 'COMPLETE-HEIGHT-STOCK.wkt').write_text(stock.wkt)
        room_polygon = shapely.from_wkt(case['photo_room_wkt'])
        x0, y0, x1, y1 = room_polygon.bounds
        if not room_polygon.equals(box(x0, y0, x1, y1)):
            raise ValueError('Working photo room must be the complete rectangle')
        # Use the original exact double 3D box constructor for this functional
        # rectangle, not a quantized 2D contour conversion.
        room = g.box(x1 - x0, y1 - y0, 1.2, -1.2,
                     ((x0 + x1) / 2, (y0 + y1) / 2))
        orientation_rows = []
        for angle in case['orientations_deg']:
            if not np.isfinite(angle):
                raise ValueError('Nonfinite orientation')
            locations = erode(stock, angle)
            (directory / f'ANGLE-{angle}-ALL-LOCATION-DOMAINS.wkt').write_text(locations.wkt)
            candidates = []
            for i, component in enumerate(getattr(locations, 'geoms', [locations])):
                if component.is_empty:
                    continue
                point = component.representative_point()
                site = {'name': f'{name}-{angle}-{i}', 'xy': [point.x, point.y], 'rotation_deg': angle}
                candidates.append({'domain_component': i, 'domain_area_mm2': component.area,
                    'domain_bounds_mm': list(component.bounds), 'site': site,
                    'whole_roof_missing': describe(g.pose(profiles['roof'], site) - source, directory, f'{angle}-{i}-roof'),
                    'whole_wall_missing': describe(g.pose(profiles['wall'], site) - source, directory, f'{angle}-{i}-wall'),
                    'assembled_full_peg_room_overlap': describe(g.pose(profiles['peg'], site, -3.6) ^ room, directory, f'{angle}-{i}-peg-room')})
            orientation_rows.append({'orientation_deg': angle, 'domain_area_mm2': locations.area, 'all_connected_domain_witnesses': candidates})
            print(name, angle, len(candidates), flush=True)
        rows.append({'case': case, 'posed_source': binding(posed), 'all_original_faces': len(faces),
                     'temporary_enclosing_query_domain_wkt': domain.wkt,
                     'complete_height_stock_wkt': stock.wkt, 'source_identity_control': describe(source - source),
                     'orientations': orientation_rows})
        (output / 'RESULTS-IN-PROGRESS.json').write_text(json.dumps({'rows': rows}, indent=2) + '\n')
    report = {'status': 'READONLY_FULL_ENVELOPE_PREFLIGHT_NOT_PAIR_OR_RELEASE_APPROVAL',
        'producer': binding(__file__), 'config': binding(config),
        'helpers': [binding(REPO / 'studies/frame-renewal/author-toolkit-r06/pair_geometry.py')],
        'controls': checks, 'whole_roof_mm': [4.3, 2.4, .5], 'roof_z_mm': [4.7, 5.2], 'rows': rows,
        'limits': ['Current floating Manifold representation, not a mathematical exact-arithmetic proof.',
                  'Every domain/component and every signed residual retained; no area/volume cutoff.',
                  'One witness per connected domain; finite orientations only. No three-site feasibility or global impossibility claim.',
                  'No source repair, additive wall design, back route, magnets, artwork, fit, native or physical approval.'],
        'print_authorized': False}
    (output / 'RESULTS.json').write_text(json.dumps(report, indent=2) + '\n')
    return {'output': str(output), 'cases': len(rows), 'print_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output), indent=2))
