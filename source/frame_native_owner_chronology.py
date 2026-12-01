#!/usr/bin/env python3
"""Query bound source-owner footprints against actual command chronology.

This is a nominal planar diagnostic, not printed-bead geometry or adhesion.
It retains every intersecting command, width, role, height and original ID.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve prior diagnostics')
    request = json.loads(config.read_text())
    inputs = [request['actual_paths']] + [r['source_owner'] for r in request['owners']]
    for item in inputs:
        if binding(item['path'])['sha256'] != item['sha256']:
            raise ValueError('Stale bound input: ' + item['path'])
    matrix = np.asarray(request['native_to_source_xy_3x3'], dtype=float)
    if (matrix.shape != (3, 3) or not np.isfinite(matrix).all()
            or not np.array_equal(matrix[2], [0, 0, 1])
            or not np.allclose(matrix[:2, :2].T @ matrix[:2, :2], np.eye(2), atol=1e-12)
            or not np.isclose(np.linalg.det(matrix[:2, :2]), 1, atol=1e-12)):
        raise ValueError('Explicit rigid XY transform required; bead widths are unchanged')
    with np.load(request['actual_paths']['path']) as archive:
        arrays = {k: archive[k] for k in archive.files}
    points = arrays['points'] @ matrix[:2, :2].T + matrix[:2, 2]
    offsets, widths = arrays['offset'], arrays['width']
    low = np.minimum.reduceat(points, offsets[:-1]) - widths[:, None] / 2
    high = np.maximum.reduceat(points, offsets[:-1]) + widths[:, None] / 2
    rows = []
    for owner in request['owners']:
        cap = shapely.from_wkt(Path(owner['source_owner']['path']).read_text())
        if cap.is_empty or not cap.is_valid:
            raise ValueError('Valid nonempty source owner required')
        bounds = cap.buffer(request['context_margin_mm']).bounds
        ids = np.flatnonzero((low[:, 0] <= bounds[2]) & (high[:, 0] >= bounds[0])
                             & (low[:, 1] <= bounds[3]) & (high[:, 1] >= bounds[1]))
        layers = []
        for z in np.unique(arrays['z']):
            if abs(z - owner['native_top_mm']) > request['half_window_z_mm'] + 1e-9:
                continue
            current = ids[arrays['z'][ids] == z]
            footprints = [LineString(points[offsets[i]:offsets[i + 1]]).buffer(
                widths[i] / 2, quad_segs=12) for i in current]
            ink = shapely.union_all(footprints)
            hits = [int(i) for i, polygon in zip(current, footprints) if polygon.intersects(cap)]
            commands = []
            for i in hits:
                command = {'command_id': i, 'line': int(arrays['line'][i]),
                           'stroke': int(arrays['stroke'][i]), 'width_mm': float(widths[i]),
                           'source_xy_points': points[offsets[i]:offsets[i + 1]].tolist()}
                for key in ['role', 'height', 'feature']:
                    if key in arrays:
                        value = arrays[key][i]
                        command[key] = value.item() if hasattr(value, 'item') else value
                commands.append(command)
            layers.append({'native_top_mm': float(z), 'context_command_ids': current.tolist(),
                           'cap_intersecting_commands': commands,
                           'cap_nominal_overlap_mm2': float(cap.intersection(ink).area),
                           'cap_to_local_context_gap_mm': None if ink.is_empty else float(cap.distance(ink))})
        rows.append({'id': owner['id'], 'native_top_mm': owner['native_top_mm'],
                     'source_owner': owner['source_owner'], 'source_area_mm2': cap.area,
                     'source_bounds_mm': list(cap.bounds), 'layers': layers})
    report = {'status': 'NOMINAL_SOURCE_OWNER_CHRONOLOGY_NOT_APPROVAL',
              'config': binding(config), 'producer': binding(__file__), 'rows': rows,
              'scope': 'Every Q12 nominal width/2 footprint intersecting each bound owner; '
                       'local context gap is not a global nearest-ink distance. No area cutoff. '
                       'No physical extrusion/adhesion, semantic waiver or print approval.',
              'print_authorized': False}
    output.write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.config, args.output)
    print(json.dumps({'rows': len(result['rows']), 'output': str(args.output)}))
