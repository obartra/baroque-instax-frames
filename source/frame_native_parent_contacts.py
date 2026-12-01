#!/usr/bin/env python3
"""Measure complete flagged extrusion parents without waiving their start flags.

Consumes the shared parser's actual polylines and the ordered-layer screen.
Previous-layer and strictly earlier same-layer contacts are separate. Nominal
bead geometry is not a physical adhesion or bridge certificate.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(a):
    required = ('points', 'offset', 'line', 'z', 'width', 'stroke', 'role')
    if any(k not in a for k in required):
        raise ValueError('Missing parser arrays.')
    n = len(a['line'])
    if n == 0 or a['points'].ndim != 2 or a['points'].shape[1] != 2:
        raise ValueError('Need nonempty XY native paths.')
    if len(a['offset']) != n + 1 or a['offset'][0] != 0 or a['offset'][-1] != len(a['points']):
        raise ValueError('Invalid polyline offsets.')
    if (a['offset'].dtype.kind not in 'iu' or np.any(a['offset'] < 0) or
            np.any(a['offset'] > len(a['points'])) or
            np.any(a['offset'][1:] <= a['offset'][:-1]) or
            np.any(np.diff(a['offset']) < 2)):
        raise ValueError('Each command needs at least two actual points.')
    if any(a[k].ndim != 1 or len(a[k]) != n for k in required[2:]):
        raise ValueError('Mismatched command arrays.')
    if any(a[k].dtype.kind not in 'fi' or not np.isfinite(a[k]).all() for k in ('points', 'z', 'width')):
        raise ValueError('Nonfinite native geometry.')
    if (np.any(a['width'] <= 0) or np.any(a['z'] <= 0) or
            np.any(a['z'][1:] < a['z'][:-1]) or
            np.any(a['line'][1:] <= a['line'][:-1]) or np.any(a['line'] <= 0)):
        raise ValueError('Require positive width/Z and strictly ordered actual lines.')
    if a['line'].dtype.kind not in 'iu' or a['stroke'].dtype.kind not in 'iu':
        raise ValueError('Actual line and parent IDs must be integral.')


def measure(a, strokes, quadrant_segments=12):
    validate(a)
    points, offsets = a['points'], a['offset']
    # Every candidate command's own width bounds its contact envelope; no
    # arbitrary search radius, component-size cutoff, or future deposition.
    lo = np.minimum.reduceat(points, offsets[:-1]) - a['width'][:, None] / 2
    hi = np.maximum.reduceat(points, offsets[:-1]) + a['width'][:, None] / 2
    layers = np.unique(a['z'])
    def line(i):
        return LineString(points[offsets[i]:offsets[i+1]])
    def bead(i):
        return line(i).buffer(float(a['width'][i]) / 2, quad_segs=quadrant_segments)
    result = []
    for st in sorted(set(strokes)):
        ids = np.flatnonzero(a['stroke'] == st)
        if not len(ids):
            raise ValueError('Flag refers to absent parent: ' + str(st))
        if np.any(np.diff(ids) != 1) or len(np.unique(a['z'][ids])) != 1:
            raise ValueError('A parent must be contiguous and occupy one logical layer.')
        if any(not np.array_equal(points[offsets[i+1]-1], points[offsets[i+1]])
               for i in ids[:-1]):
            raise ValueError('A parent must be XY-contiguous, without an intervening travel.')
        z = float(a['z'][ids[0]])
        prior = layers[layers < z]
        pz = float(prior[-1]) if len(prior) else None
        foot = unary_union([bead(i) for i in ids])
        bounds = np.asarray(foot.bounds)
        near = ((lo[:, 0] <= bounds[2]) & (hi[:, 0] >= bounds[0]) &
                (lo[:, 1] <= bounds[3]) & (hi[:, 1] >= bounds[1]))
        pi = np.flatnonzero(near & (a['z'] == pz)) if pz is not None else []
        ei = np.flatnonzero(near & (a['z'] == z) & (a['line'] < a['line'][ids[0]]))
        previous = unary_union([bead(i) for i in pi])
        earlier = unary_union([bead(i) for i in ei])
        row = {'stroke': int(st), 'top': z, 'previous_top': pz,
               'lines': [int(a['line'][ids[0]]), int(a['line'][ids[-1]])],
               'commands': len(ids), 'roles': sorted(set(map(str, a['role'][ids]))),
               'bounds_XY': list(foot.bounds), 'bead_area_mm2': foot.area,
               'previous_contact': bool(foot.intersects(previous)),
               'strictly_earlier_contact': bool(foot.intersects(earlier)),
               'previous_overlap_mm2': foot.intersection(previous).area,
               'strictly_earlier_overlap_mm2': foot.intersection(earlier).area,
               'coverage': {}}
        for name, support in [('previous', previous), ('previous_or_earlier', previous.union(earlier))]:
            uncovered = 0.0
            intervals = []
            length = 0.0
            for i in ids:
                path = line(i)
                missing = path.difference(support.buffer(float(a['width'][i]) / 2, quad_segs=quadrant_segments))
                uncovered += missing.length
                intervals.append({'line': int(a['line'][i]), 'uncovered_centerline_mm': missing.length})
                length += path.length
            start = Point(points[offsets[ids[0]]]).buffer(float(a['width'][ids[0]]) / 2, quad_segs=quadrant_segments)
            end = Point(points[offsets[ids[-1]+1]-1]).buffer(float(a['width'][ids[-1]]) / 2, quad_segs=quadrant_segments)
            row['coverage'][name] = {'centerline_mm': length,
                'uncovered_centerline_mm': uncovered,
                'start_contact': bool(start.intersects(support)),
                'end_contact': bool(end.intersects(support)),
                'per_command': intervals}
        result.append(row)
    return result


def validate_flags(a, flags):
    """A retained flag must identify the actual parser command it describes.

    Width/role changes may start a flagged group inside a complete parent, so
    joining to the parent's first line alone would reject legitimate flags.
    """
    validate(a)
    for flag in flags:
        line = flag.get('line')
        if isinstance(line, bool) or not isinstance(line, int):
            raise ValueError('A flag needs an integral actual line.')
        i = int(np.searchsorted(a['line'], line))
        if i >= len(a['line']) or int(a['line'][i]) != line:
            raise ValueError('A flag refers to an absent actual line.')
        xy = np.asarray(flag.get('xy'), dtype=float)
        if (flag.get('stroke') != int(a['stroke'][i]) or
                flag.get('z') != float(a['z'][i]) or
                flag.get('width') != float(a['width'][i]) or
                flag.get('role') != str(a['role'][i]) or
                xy.shape != (2,) or
                not np.array_equal(xy, a['points'][a['offset'][i]])):
            raise ValueError('Retained flag does not match its actual parser command.')


def run(paths_directory, output):
    d = paths_directory.resolve()
    if output.exists():
        raise ValueError('Preserve existing evidence; choose a fresh output.')
    pp, sp, ap = (d / n for n in ('ACTUAL-PATHS.npz', 'ALL-LAYER-SCREEN.json', 'PARSE-AUDIT.json'))
    screen, audit = json.loads(sp.read_text()), json.loads(ap.read_text())
    if screen['gcode_sha256'] != audit['gcode_sha256']:
        raise ValueError('Screen and parser identify different Gcode.')
    with np.load(pp, allow_pickle=False) as loaded:
        arrays = {k: loaded[k] for k in loaded.files}
    flags = screen['all_stroke_start_flags']
    validate_flags(arrays, flags)
    rows = measure(arrays, [q['stroke'] for q in flags])
    bind = lambda p: {'path': str(p.resolve()), 'sha256': digest(p)}
    report = {'scope': __doc__, 'inputs': [bind(p) for p in (pp, sp, ap)],
        'producer': bind(Path(__file__)), 'gcode_sha256': audit['gcode_sha256'],
        'quadrant_segments': 12, 'start_flags_retained': flags,
        'provenance_limit': 'Matching parser/screen Gcode labels plus exact flag-command joins do not authenticate the NPZ derivation. Verify the external parser/factory output bindings separately.',
        'cases': rows, 'parents_with_no_previous_or_earlier_contact':
            [r['stroke'] for r in rows if not r['previous_contact'] and not r['strictly_earlier_contact']],
        'not_established': ['physical adhesion', 'bridge viability', 'source anatomy', 'safe unsupported starts',
                            'independent approval', 'all native feature fidelity'], 'print_authorized': False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    return {'parents': len(rows), 'zero_contact_parents': report['parents_with_no_previous_or_earlier_contact'],
            'output': str(output), 'approval': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--paths-directory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(run(args.paths_directory, args.output), indent=2))
