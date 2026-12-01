#!/usr/bin/env python3
"""R02 array-only whole-parent reversal with explicitly declared lineage fields.

The strict core-schema R01 remains unchanged; this revision retains additional
per-command fields only when their exact names are bound in the config.
Never emits machine commands.

Selection and contact/physical eligibility are external, hash-bound evidence.
This adapter preserves every command's complete sampled polyline and metadata,
reversing selected whole open parents in their existing parent-block positions.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def build(config_path, output):
    config_path, output = Path(config_path), Path(output)
    config = json.loads(config_path.read_text())
    if config['scope'] != 'ARRAY_ONLY_COMPLETE_OPEN_PARENT_REVERSAL':
        raise ValueError('Unexpected scope')
    for item in [config['paths'], *config['eligibility_evidence']]:
        if binding(item['path']) != item:
            raise ValueError('Stale or noncanonical input binding')
    with np.load(config['paths']['path'], allow_pickle=False) as data:
        a = {k: data[k] for k in data.files}
    core = {'points', 'offset', 'z', 'line', 'width', 'height', 'volume', 'role', 'tool', 'stroke'}
    declared = config.get('expected_array_fields', sorted(core))
    if not isinstance(declared, list) or len(set(declared)) != len(declared) or not core <= set(declared) or set(a) != set(declared):
        raise ValueError('Unknown declared array schema; no fields silently dropped')
    n = len(a['z'])
    off, pts = a['offset'], a['points']
    if off.shape != (n + 1,) or off[0] != 0 or off[-1] != len(pts) or np.any(np.diff(off) < 2):
        raise ValueError('Invalid complete polylines')
    if pts.ndim != 2 or pts.shape[1] != 2 or not np.isfinite(pts).all():
        raise ValueError('Invalid XY')
    for key in set(a) - {'points', 'offset'}:
        if a[key].shape != (n,):
            raise ValueError('Invalid metadata shape: ' + key)
    for key in ('z', 'width', 'height', 'volume'):
        if not np.isfinite(a[key]).all() or np.any(a[key] <= 0):
            raise ValueError('Invalid positive metadata: ' + key)
    if np.any(np.diff(a['z']) < 0):
        raise ValueError('Nonchronological physical courses')
    parents = config['reverse_complete_parent_ids']
    if not parents or any(type(x) is not int for x in parents) or len(set(parents)) != len(parents):
        raise ValueError('Require unique integer parent IDs')
    perm = np.arange(n, dtype=np.int64)
    reversed_source = np.zeros(n, dtype=bool)
    spans = []
    for parent in parents:
        ids = np.flatnonzero(a['stroke'] == parent)
        if not len(ids) or ids[-1] - ids[0] + 1 != len(ids):
            raise ValueError('Missing/noncontiguous parent')
        if not np.all(a['z'][ids] == a['z'][ids[0]]) or not np.all(a['tool'][ids] == a['tool'][ids[0]]):
            raise ValueError('Parent crosses course/tool')
        if not np.array_equal(pts[off[ids[0]]], pts[off[ids[-1] + 1] - 1]):
            pass
        else:
            raise ValueError('Closed parent needs a separately declared seam method')
        if len(ids) > 1 and not np.array_equal(pts[off[ids[:-1] + 1] - 1], pts[off[ids[1:]]]):
            raise ValueError('Disconnected parent')
        perm[ids] = ids[::-1]
        reversed_source[ids] = True
        spans.append({'parent': parent, 'original_span_inclusive': [int(ids[0]), int(ids[-1])], 'commands': len(ids)})
    inverse = np.empty(n, np.int64)
    inverse[perm] = np.arange(n)
    lengths = np.diff(off)[perm]
    newoff = np.r_[0, np.cumsum(lengths)]
    command = np.repeat(np.arange(n), lengths)
    local = np.arange(len(pts)) - np.repeat(newoff[:-1], lengths)
    old = perm[command]
    gather = np.where(reversed_source[old], off[old + 1] - 1 - local, off[old] + local)
    b = {k: v[perm] for k, v in a.items() if k not in ('points', 'offset')}
    b['offset'], b['points'] = newoff, pts[gather]
    if not np.array_equal(b['z'], a['z']) or not np.array_equal(b['stroke'], a['stroke']):
        raise AssertionError('Parent positions or courses changed')
    for key in set(a) - {'points', 'offset'}:
        if not np.array_equal(b[key][inverse], a[key]):
            raise AssertionError('Metadata lost: ' + key)
    if not np.array_equal(np.sort(gather), np.arange(len(pts))):
        raise AssertionError('A point record was lost or duplicated')
    if not np.array_equal(b['points'][np.argsort(gather)], pts):
        raise AssertionError('Inverse point recovery failed')
    if output.exists():
        raise ValueError('Output already exists')
    output.mkdir(parents=True)
    np.savez_compressed(output / 'ACTUAL-PATHS.npz', **b)
    np.savez_compressed(output / 'REVERSAL-ROW-MAPPING.npz', output_to_input=perm, input_to_output=inverse,
                        reversed_input_command=reversed_source)
    report = {'status': 'ARRAY_ONLY_COMPLETE_PARENT_REVERSALS_NOT_GCODE_NOT_APPROVAL',
              'config': binding(config_path), 'producer': binding(__file__), 'source': config['paths'],
              'eligibility_evidence': config['eligibility_evidence'],
              'output': binding(output / 'ACTUAL-PATHS.npz'), 'mapping': binding(output / 'REVERSAL-ROW-MAPPING.npz'),
              'complete_parent_spans': spans, 'reversed_parents': len(parents),
              'reversed_commands': int(reversed_source.sum()), 'original_commands': n,
              'all_metadata_and_complete_point_records_inverse_recoverable': True,
              'parent_blocks_and_course_rows_unchanged': True, 'added_or_deleted_extrusion_commands': 0,
              'source_gcode_provenance_is_not_an_output_machine_stream': True,
              'not_established': ['Ordered contact regression screen', 'Physical deposition and pressure',
                                  'Machine state/travel reconstruction', 'Geometry/fit/back approval'],
              'print_authorized': False, 'publication_authorized': False}
    (output / 'REVERSAL-READBACK.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    r = build(args.config, args.output)
    print(json.dumps({k: r[k] for k in ('status', 'reversed_parents', 'reversed_commands', 'original_commands')}))
