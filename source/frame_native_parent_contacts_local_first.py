#!/usr/bin/env python3
"""Contact-first diagnostic using legacy local support sets and cached Q12 beads.

Unlike the global-prefix first adapter, this preserves the legacy per-parent
bounding-box selection and union order. It omits centreline coverage explicitly.
Only complete logical-course ranges are searched; no area or distance waiver.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from frame_native_parent_contacts import validate, validate_flags
from frame_native_parent_contacts_first import binding


def measure_contacts(a, strokes, on_parent=None):
    validate(a)
    points, offsets, zs = a['points'], a['offset'], a['z']
    low = np.minimum.reduceat(points, offsets[:-1]) - a['width'][:, None] / 2
    high = np.maximum.reduceat(points, offsets[:-1]) + a['width'][:, None] / 2
    layers, layer_starts = np.unique(zs, return_index=True)
    layer_stops = np.r_[layer_starts[1:], len(zs)]
    starts = np.r_[0, np.flatnonzero(np.diff(a['stroke'])) + 1]
    stops = np.r_[starts[1:], len(zs)]
    spans = {int(a['stroke'][i]): (int(i), int(j)) for i, j in zip(starts, stops)}
    if len(spans) != len(starts):
        raise ValueError('Repeated noncontiguous parent ID.')
    chosen = []
    for st in set(strokes):
        if isinstance(st, (bool, np.bool_)) or not isinstance(st, (int, np.integer)):
            raise ValueError('Integral actual parent ID required.')
        if int(st) not in spans:
            raise ValueError('Absent actual parent.')
        i, j = spans[int(st)]
        if zs[i] != zs[j - 1] or any(not np.array_equal(points[offsets[k+1]-1], points[offsets[k+1]]) for k in range(i, j-1)):
            raise ValueError('Parent must be one-course/XY-contiguous.')
        chosen.append((i, j, int(st)))
    chosen.sort()
    cache, active, rows = {}, None, []

    def bead(i):
        if i not in cache:
            cache[i] = LineString(points[offsets[i]:offsets[i+1]]).buffer(float(a['width'][i])/2, quad_segs=12)
        return cache[i]

    def nearby(i, j, bounds):
        ids = np.arange(i, j, dtype=int)
        hit = ((low[ids, 0] <= bounds[2]) & (high[ids, 0] >= bounds[0]) &
               (low[ids, 1] <= bounds[3]) & (high[ids, 1] >= bounds[1]))
        return ids[hit]

    for lo, hi, st in chosen:
        z = float(zs[lo]); layer = int(np.searchsorted(layers, z))
        pz = float(layers[layer-1]) if layer else None
        if active != z:
            cache = {i: q for i, q in cache.items() if zs[i] == z or zs[i] == pz}
            active = z
        foot = unary_union([bead(i) for i in range(lo, hi)])
        bounds = foot.bounds
        pi = nearby(int(layer_starts[layer-1]), int(layer_stops[layer-1]), bounds) if layer else []
        ei = nearby(int(layer_starts[layer]), lo, bounds)
        previous = unary_union([bead(int(i)) for i in pi])
        earlier = unary_union([bead(int(i)) for i in ei])
        start = Point(points[offsets[lo]]).buffer(float(a['width'][lo])/2, quad_segs=12)
        end = Point(points[offsets[hi]-1]).buffer(float(a['width'][hi-1])/2, quad_segs=12)
        row = dict(stroke=st, top=z, previous_top=pz,
                   lines=[int(a['line'][lo]), int(a['line'][hi-1])], commands=hi-lo,
                   roles=sorted(set(map(str, a['role'][lo:hi]))), bounds_XY=list(bounds),
                   bead_area_mm2=float(foot.area), previous_contact=bool(foot.intersects(previous)),
                   strictly_earlier_contact=bool(foot.intersects(earlier)),
                   previous_overlap_mm2=float(foot.intersection(previous).area),
                   strictly_earlier_overlap_mm2=float(foot.intersection(earlier).area),
                   coverage={name: dict(start_contact=bool(start.intersects(support)), end_contact=bool(end.intersects(support)))
                             for name, support in [('previous', previous), ('previous_or_earlier', previous.union(earlier))]},
                   previous_selected_command_count=len(pi), strictly_earlier_selected_command_count=len(ei),
                   coverage_centerline_not_computed=True)
        rows.append(row)
        if on_parent is not None:
            on_parent(row, foot)
    return rows


def run(config):
    config = Path(config).resolve(); k = json.loads(config.read_text())
    out = Path(k['output_directory']).resolve()
    if k.get('diagnostic_only') is not True or out.exists():
        raise ValueError('Explicit diagnostic/new directory required.')
    for name in ('actual_paths', 'screen', 'parse_audit'):
        if binding(k[name]['path']) != k[name]:
            raise ValueError('Stale input: ' + name)
    screen = json.loads(Path(k['screen']['path']).read_text())
    audit = json.loads(Path(k['parse_audit']['path']).read_text())
    if screen['gcode_sha256'] != audit['gcode_sha256']:
        raise ValueError('Different Gcode subjects.')
    with np.load(k['actual_paths']['path'], allow_pickle=False) as loaded:
        a = {n: loaded[n] for n in loaded.files}
    flags = screen['all_stroke_start_flags']; validate_flags(a, flags)
    out.mkdir(parents=True); rows, descriptors = [], []
    header = dict(config=binding(config), producer=binding(__file__),
                  inputs={n: k[n] for n in ('actual_paths', 'screen', 'parse_audit')},
                  gcode_sha256=audit['gcode_sha256'], all_original_start_flags=flags, scope=__doc__)
    bank = out / 'COMPLETE-PARENT-FOOTPRINTS.wkb.gz'
    with bank.open('wb') as stream:
        def commit(row, foot):
            raw = shapely.to_wkb(foot); data = gzip.compress(raw, mtime=0)
            descriptors.append(dict(offset=stream.tell(), length=len(data), raw_sha256=hashlib.sha256(raw).hexdigest()))
            stream.write(data); stream.flush(); rows.append(dict(**row, geometry_ref=len(descriptors)-1))
            temp = out / 'COMPLETE-PARENTS-PREFIX.json.tmp'
            temp.write_text(json.dumps(dict(**header, complete_parents=len(rows), cases=rows, geometry_descriptors=descriptors), separators=(',', ':'), allow_nan=False)+'\n')
            temp.replace(out / 'COMPLETE-PARENTS-PREFIX.json')
        measure_contacts(a, [f['stroke'] for f in flags], commit)
    report = dict(**header, status='COMPLETE_LOCAL_CONTACT_FIRST_NOT_APPROVAL', complete_parents=len(rows),
                  cases=rows, geometry_descriptors=descriptors, complete_parent_footprints=binding(bank),
                  original_start_flag_count=len(flags), per_command_centerline_coverage='NOT_COMPUTED',
                  support_union_sequence='Legacy actual-command bounding-box selection and order; beads cached across two active courses.',
                  print_authorized=False)
    result = out / 'COMPLETE-PARENTS.json'; result.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    return binding(result)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--config', type=Path, required=True)
    print(json.dumps(run(p.parse_args().config), indent=2))
