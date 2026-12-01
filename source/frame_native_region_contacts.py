#!/usr/bin/env python3
"""Compare complete native parents selected by frozen feature windows.

A fast experimental locator, not a full-layer screen, source-fidelity check or
physical approval. Windows select complete parents; they never crop deposits.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from frame_factory import bound, digest, load, save
from frame_native_parent_contacts import validate, measure


def run(config, output):
    config, output = config.resolve(), output.resolve()
    if output.exists():
        raise ValueError('Preserve the existing comparison.')
    k = load(config)
    shift = np.asarray(k['source_to_native_xy_translation_mm'], dtype=float)
    if shift.shape != (2,) or not np.isfinite(shift).all():
        raise ValueError('Require a finite XY-only native translation.')
    regions = []
    for r in k['regions']:
        box = np.asarray(r['source_XY_bounds_mm'], dtype=float)
        z = np.asarray(r['TOP_range_mm'], dtype=float)
        if (box.shape != (4,) or z.shape != (2,) or
                not np.isfinite(box).all() or not np.isfinite(z).all() or
                box[0] >= box[2] or box[1] >= box[3] or z[0] > z[1]):
            raise ValueError('Invalid prospective feature window.')
        regions.append((r, box + np.tile(shift, 2), z))
    results = {}
    for label in ('baseline', 'candidate'):
        ref = bound(config.parent, k[label])
        with np.load(ref['path'], allow_pickle=False) as d:
            a = {name: d[name] for name in d.files}
        validate(a)
        lo = np.minimum.reduceat(a['points'], a['offset'][:-1]) - a['width'][:, None]/2
        hi = np.maximum.reduceat(a['points'], a['offset'][:-1]) + a['width'][:, None]/2
        selected = []
        for r, b, z in regions:
            near = ((lo[:, 0] <= b[2]) & (hi[:, 0] >= b[0]) &
                    (lo[:, 1] <= b[3]) & (hi[:, 1] >= b[1]) &
                    (a['z'] >= z[0]) & (a['z'] <= z[1]))
            selected.append({**r, 'native_XY_bounds_mm': b.tolist(),
                             'selected_parent_ids': np.unique(a['stroke'][near]).tolist()})
        ids = sorted({s for r in selected for s in r['selected_parent_ids']})
        rows = measure(a, ids, quadrant_segments=12)
        no_contact = {r['stroke'] for r in rows if not r['previous_contact'] and
                      not r['strictly_earlier_contact']}
        for r in selected:
            r['no_previous_or_earlier_contact_parent_ids'] = sorted(
                no_contact.intersection(r['selected_parent_ids']))
        results[label] = {'input': ref, 'regions': selected, 'complete_parent_cases': rows}
    report = {'status': 'FINITE_REGION_CAUSAL_LOCATOR_NOT_APPROVAL',
              'config': {'path': str(config), 'sha256': digest(config)},
              'producer': {'path': str(Path(__file__).resolve()), 'sha256': digest(__file__)},
              'source_to_native_xy_translation_mm': shift.tolist(), 'results': results,
              'scope': 'Command bead AABBs select all complete parents intersecting each '
                       'window. Complete parent footprints and strictly ordered prior/earlier '
                       'contacts use the unchanged shared helper. No area cutoff, path '
                       'cropping, future-contact waiver, whole-frame or physical claim.',
              'print_authorized': False}
    save(output, report)
    return {label: r['regions'] for label, r in results.items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(run(a.config, a.output), indent=2))
