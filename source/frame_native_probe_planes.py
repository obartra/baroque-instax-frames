#!/usr/bin/env python3
"""Bind finite source queries to actual Bambu logical slice midplanes.

This bounded preflight handles one nonsequential, supports/raft-off object
stack. The native first-layer bottom is an explicit caller contract. It does
not infer object placement from a source mesh, extrusion HEIGHT or print tops.
The existing finite-ray recipe and independent review are still required.
"""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

import numpy as np
from frame_factory import bound, digest, load, save

INPUTS = ('paths', 'parse_audit', 'parse_record', 'project', 'sliced', 'gcode', 'source_mesh')
TOP = re.compile(r'; Z_HEIGHT: ([0-9]+(?:\.[0-9]+)?)$')
COUNT = re.compile(r'; total layer number: ([0-9]+)$')


def derive(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve prior configured queries; choose a new output.')
    k = load(config)
    inputs = {name: bound(config.parent, k[name]) for name in INPUTS}
    extra = k.get('additional_source_meshes', [])
    if not isinstance(extra, list):
        raise ValueError('Additional sources require a list of hash-bound material solids.')
    if extra:
        inputs['additional_source_meshes'] = [bound(config.parent, q) for q in extra]
    audit, record = (load(Path(inputs[name]['path'])) for name in ('parse_audit', 'parse_record'))
    if record.get('status') != 'COMPLETE' or not audit.get('embedded_gcode_equal'):
        raise ValueError('A completed, embedded-equal native parse is required.')
    recorded = {str(Path(x['path']).resolve()): x['sha256'] for x in record['outputs']}
    for name in ('paths', 'parse_audit'):
        if recorded.get(inputs[name]['path']) != inputs[name]['sha256']:
            raise ValueError('Native parse output binding mismatch: ' + name)
    for name in ('project', 'sliced', 'gcode'):
        argv = record['argv']; option = '--' + name
        if (option not in argv or
                str(Path(argv[argv.index(option) + 1]).resolve()) != inputs[name]['path'] or
                audit[name + '_sha256'] != inputs[name]['sha256']):
            raise ValueError('Native parse invocation/payload mismatch: ' + name)
    settings = audit.get('settings', {})
    if settings.get('raft_layers') != '0' or settings.get('enable_support') != '0':
        raise ValueError('This bounded adapter requires verified supports and raft OFF.')
    contract = k.get('logical_plane_contract', {})
    if contract.get('scope') != 'single_nonsequential_object_stack':
        raise ValueError('Declare a single nonsequential object stack.')
    try:
        bottom = Decimal(str(contract['first_native_layer_bottom_mm']))
    except (KeyError, InvalidOperation):
        raise ValueError('Declare the actual first native layer bottom.') from None
    if not bottom.is_finite() or bottom < 0:
        raise ValueError('Invalid first native layer bottom.')
    evidence = bound(config.parent, contract['geometry_plane_formula_evidence'])
    lines = Path(inputs['gcode']['path']).read_text().splitlines()
    layers, counts, top_lines = [], [], []
    for i, text in enumerate(lines):
        if m := COUNT.fullmatch(text):
            counts.append(int(m[1]))
        if TOP.fullmatch(text):
            top_lines.append(i + 1)
        if text == '; CHANGE_LAYER':
            m = TOP.fullmatch(lines[i + 1]) if i + 1 < len(lines) else None
            if not m:
                raise ValueError('Unpaired logical layer marker.')
            top = Decimal(m[1])
            if top <= bottom:
                raise ValueError('Logical layers must increase; sequential/reset stack is unsupported.')
            layers.append({'marker_line': i + 1, 'top_line': i + 2,
                           'bottom': bottom, 'top': top, 'mid': (bottom + top) / 2})
            bottom = top
    if (len(counts) != 1 or counts[0] != len(layers) or not layers or
            top_lines != [x['top_line'] for x in layers]):
        raise ValueError('Native logical marker/count mismatch.')
    a = dict(np.load(inputs['paths']['path'], allow_pickle=False))
    native_lines, native_z = a.get('line'), a.get('z')
    if (native_lines is None or native_z is None or native_lines.ndim != 1 or
            native_z.ndim != 1 or not len(native_lines) or
            len(native_lines) != len(native_z) or
            not np.issubdtype(native_lines.dtype, np.integer) or
            not np.issubdtype(native_z.dtype, np.number) or
            np.issubdtype(native_z.dtype, np.complexfloating) or
            not np.isfinite(native_z).all() or
            np.any(native_lines < 1) or np.any(native_lines > len(lines)) or
            np.any(native_lines[1:] <= native_lines[:-1])):
        raise ValueError('Aligned finite positive Z and unique integer in-file lines required.')
    # The existing parser's logical_layers field counts unique positive model
    # heights, not every Gcode logical marker. Empty model layers are retained
    # by the metadata above and must not be compared to this different count.
    if audit.get('logical_layers') != len(np.unique(native_z)):
        raise ValueError('Native audit positive-Z count mismatch.')
    for number in native_lines:
        tokens = lines[int(number) - 1].split(';', 1)[0].split()
        if not tokens or tokens[0] not in ('G0', 'G1', 'G2', 'G3'):
            raise ValueError('Positive native line does not identify a model motion command.')
    for category in ('roles', 'tools'):
        counts = audit.get(category)
        if (not isinstance(counts, dict) or not counts or
                any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in counts.values()) or
                sum(counts.values()) != len(native_lines)):
            raise ValueError('Native audit positive-command count mismatch: ' + category)
    starts = np.array([x['marker_line'] for x in layers])
    layer_ids = np.searchsorted(starts, a['line'], side='right') - 1
    if (np.any(layer_ids < 0) or
            any(float(layers[int(j)]['top']) != float(z) for j, z in zip(layer_ids, a['z']))):
        raise ValueError('Positive native commands disagree with logical layer markers.')
    targets = []
    for target in k['targets']:
        interval = target['positive_line_range']
        if (not isinstance(interval, list) or len(interval) != 2 or
                any(isinstance(x, bool) or not isinstance(x, int) for x in interval)):
            raise ValueError('Target interval requires two integer positive line IDs.')
        first, last = interval
        if first < 1 or last > len(lines):
            raise ValueError('Target line bounds must be positive and within the native file.')
        ids = np.flatnonzero((a['line'] >= first) & (a['line'] <= last))
        if first > last or not len(ids):
            raise ValueError('No valid positive target interval: ' + target['id'])
        indices = np.unique(layer_ids[ids])
        if len(indices) != 1:
            raise ValueError('Target crosses logical layers: ' + target['id'])
        index = int(indices[0]); current = layers[index]
        previous = layers[index - 1] if index else None
        values = list(target.get('source_probe_native_z_mm', []))
        if any(isinstance(x, bool) or not isinstance(x, (float, int)) or not np.isfinite(x) for x in values):
            raise ValueError('Finite numeric extra query heights required.')
        mids = [current['mid']] + ([previous['mid']] if previous else [])
        values = sorted(set(values + [float(x) for x in mids]))
        def plane(x):
            return None if x is None else {name + '_mm': str(x[name]) for name in ('bottom', 'top', 'mid')}
        targets.append({**target, 'source_probe_native_z_mm': values,
                        'derived_logical_planes': {'current': plane(current), 'previous': plane(previous),
                            'current_marker_line': current['marker_line'],
                            'extrusion_height_used_for_midplane': False}})
    result = {**k, **inputs, 'targets': targets,
              'derived_plane_preflight': {
                  'status': 'LOGICAL_MIDPLANES_DERIVED_NOT_SOURCE_OR_PRINT_APPROVAL',
                  'producer': {'path': str(Path(__file__).resolve()), 'sha256': digest(__file__)},
                  'origin_config': {'path': str(config), 'sha256': digest(config)},
                  'formula_evidence': evidence, 'logical_layer_count': len(layers),
                  'first_bottom_mm': str(layers[0]['bottom']),
                  'limits': ['The first native bottom and nonsequential scope are declared, not inferred.',
                             'Matching native metadata is not instrumented slicer sampling.',
                             'No source containment, anatomy, adhesion, manufacturing or print approval.']},
              'print_authorized': False, 'publication_authorized': False}
    save(output, result)
    return {'output': str(output), 'sha256': digest(output), 'targets': len(targets),
            'status': result['derived_plane_preflight']['status']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(derive(a.config, a.output), indent=2))
