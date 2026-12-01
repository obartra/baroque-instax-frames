#!/usr/bin/env python3
"""Compare fixed baseline bead targets with actual adjacent candidate layers.

This measures nominal deposited footprints, not CAD fidelity or physical
adhesion. A disappearing cap is recorded as zero; it never becomes a pass.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union

from frame_factory import bound, digest, load, save


def compare(config, output):
    config = config.resolve(); output = output.resolve()
    if output.exists():
        raise ValueError('Preserve existing comparison evidence; choose a new revision.')
    k = load(config)
    files = {name: bound(config.parent, k[name]) for name in ('baseline', 'candidate')}
    a, b = [dict(np.load(files[name]['path'], allow_pickle=False))
            for name in ('baseline', 'candidate')]
    for data in (a, b):
        n = len(data['line'])
        if (len(data['offset']) != n+1 or data['offset'][0] != 0 or
                data['offset'][-1] != len(data['points']) or
                np.any(np.diff(data['offset']) < 2) or
                not all(np.isfinite(data[x]).all() for x in ('points', 'width', 'z')) or
                np.any(data['width'] <= 0)):
            raise ValueError('Invalid actual-path arrays.')
    offsets = k['layer_offsets_mm']
    if not offsets or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in offsets):
        raise ValueError('Supply finite adjacent layer offsets.')
    bmin = np.minimum.reduceat(b['points'], b['offset'][:-1], axis=0)
    bmax = np.maximum.reduceat(b['points'], b['offset'][:-1], axis=0)
    padding = float(b['width'].max())/2 + 1e-6

    def path(data, i):
        return LineString(data['points'][data['offset'][i]:data['offset'][i+1]])

    def bead(data, i):
        return path(data, i).buffer(float(data['width'][i])/2, quad_segs=12)

    rows = []
    for target in k['targets']:
        z = target['z']
        first, last = target['baseline_parent_lines']
        if not math.isfinite(z) or first > last:
            raise ValueError('Invalid fixed target.')
        ai = np.flatnonzero((a['line'] >= first) & (a['line'] <= last) & (abs(a['z']-z) < 1e-6))
        if not len(ai):
            raise ValueError('Target has no actual baseline deposits.')
        footprint = unary_union([bead(a, i) for i in ai])
        lo = np.array(footprint.bounds[:2]) - padding
        hi = np.array(footprint.bounds[2:]) + padding
        near = (bmin[:,0] < hi[0]) & (bmax[:,0] > lo[0]) & (bmin[:,1] < hi[1]) & (bmax[:,1] > lo[1])
        row = {**target, 'baseline_target_area_mm2': footprint.area, 'candidate_layers': []}
        for dz in offsets:
            zz = z + dz
            ids = np.flatnonzero(near & (abs(b['z']-zz) < 1e-6))
            touching = [(i, bead(b, i)) for i in ids if bead(b, i).intersects(footprint)]
            row['candidate_layers'].append({'z': zz,
                'target_overlap_mm2': footprint.intersection(unary_union([p for _, p in touching])).area,
                'actual_deposits': [{'line': int(b['line'][i]), 'role': str(b['role'][i]),
                    'width': float(b['width'][i]), 'length_mm': path(b, i).length} for i, _ in touching]})
        rows.append(row)
    report = {'status': 'DIAGNOSTIC_ONLY_NO_APPROVAL', 'print_authorized': False,
        'scope': 'Fixed nominal baseline bead targets at specified adjacent candidate layers; not ordered anchoring, source fidelity or physical approval.',
        'config': {'path': str(config), 'sha256': digest(config)},
        'script_sha256': digest(__file__), 'inputs': files, 'cases': rows}
    save(output, report)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    compare(a.config, a.output)
