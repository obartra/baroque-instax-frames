#!/usr/bin/env python3
"""Validate cached full-slab inventories/reports before calling frozen v2.

This wrapper validates provenance, the complete command partition, and finite
case metadata. It does not rebuild footprints or recompute slab projections.
The frozen helper remains the producer of every geometric result.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import sys

import numpy as np
import shapely

import frame_native_full_slab_film_mask_cached_v2 as cached

FROZEN_CACHED_SHA256 = '44491df99ac65ca2c4f2a078d95a7f9d98999d3b5b09b3678b4930074b3e64c4'
FROZEN_MATH_SHA256 = {
    'frame_native_full_slab_film_mask.py': '7ab4bb40eef684a355a9461348d92cde4cbf0fc615eb1e775660ab344ead5fde',
    'frame_native_oblique_film_mask.py': '74873677468558500bbb7d19ee5e1ef09c47b2e5a5a3ea23e99d56778e486d5d',
    'frame_native_parent_contacts.py': '54a8ed65659e6dedcaadd4868d647a49e2dcadedf1b173356aa0f995be5b49be',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text())


def contract(config):
    require(not sys.flags.optimize, 'Run without -O: frozen v2 uses assertions.')
    helper = Path(cached.__file__).resolve()
    require(cached.binding(helper)['sha256'] == FROZEN_CACHED_SHA256,
            'Frozen cached helper changed; new review required.')
    k, inputs = cached.contract(Path(config))
    declared = {str(cached.checked(b)): b['sha256'] for b in k['producer_dependencies']}
    for name, digest in FROZEN_MATH_SHA256.items():
        path = helper.with_name(name)
        require(cached.binding(path)['sha256'] == digest, 'Frozen math dependency changed: ' + name)
        require(declared.get(str(path)) == digest, 'Missing frozen math dependency: ' + name)
    for key in ('poses', 'views', 'thickness_probes_mm', 'epsilon_floor_controls_mm'):
        values = [json.dumps(x, sort_keys=True, allow_nan=False) for x in k[key]]
        require(len(values) == len(set(values)), 'Duplicate declared finite case: ' + key)
    require(len({v[0] for v in k['views']}) == len(k['views']), 'Duplicate declared view name.')
    return k, inputs


def geometry(record):
    path = cached.checked(record)
    raw = gzip.decompress(path.read_bytes())
    require(hashlib.sha256(raw).hexdigest() == record['uncompressed_WKB_sha256'],
            'Uncompressed WKB hash mismatch: ' + str(path))
    g = shapely.from_wkb(raw)
    require(g.is_valid, 'Invalid saved geometry: ' + str(path))
    require(record['geom_type'] == g.geom_type, 'Geometry type metadata mismatch.')
    require(type(record['empty']) is bool and record['empty'] == bool(g.is_empty),
            'Geometry empty metadata mismatch.')
    require(record['area_mm2'] == float(g.area), 'Geometry area metadata mismatch.')
    require(record['bounds'] == ([] if g.is_empty else list(g.bounds)),
            'Geometry bounds metadata mismatch.')
    return g


def validate_bank(config, bank):
    config, bank = Path(config).resolve(), Path(bank).resolve()
    k, inputs = contract(config)
    j = read_json(bank)
    require(j['config'] == cached.binding(config), 'Bank config binding mismatch.')
    require(j['inputs'] == inputs, 'Bank input bindings mismatch.')
    require(j['producer'] == cached.binding(Path(cached.__file__)), 'Bank producer mismatch.')
    require(j['qualified_math_producers'] == k['producer_dependencies'], 'Bank math bindings mismatch.')
    require(j['all_positive_commands_inventoried'] is True, 'Bank is not a complete inventory.')
    with np.load(inputs['actual_paths']['path'], allow_pickle=False) as data:
        required = ('points', 'offset', 'line', 'z', 'width', 'stroke', 'role', 'height', 'volume')
        a = {name: data[name] for name in required}
    cached.validate_paths(a)
    n = len(a['line'])
    for key in ('height', 'volume'):
        require(a[key].shape == (n,) and np.isfinite(a[key]).all() and np.all(a[key] > 0),
                'Actual positive ' + key + ' required.')
    unique = np.unique(np.column_stack([a['z'], a['height']]), axis=0)
    groups = j['groups']
    require(j['actual_positive_commands'] == n, 'Bank positive-command count mismatch.')
    require(j['actual_course_count'] == len(np.unique(a['z'])), 'Bank course count mismatch.')
    require(j['exact_TOP_HEIGHT_group_count'] == len(groups) == len(unique), 'Bank group count mismatch.')
    maximum = max([k['floor_z_mm'] + p[2] + t for p in k['poses'] for t in k['thickness_probes_mm']]
                  + [k['floor_z_mm'] + e + .0001 for e in k['epsilon_floor_controls_mm']])
    require(j['maximum_tested_stock_Z_mm'] == maximum, 'Bank stock eligibility ceiling mismatch.')
    tr = np.asarray(k['native_to_installed_translation_mm'], float)
    seen = np.zeros(n, dtype=bool)
    for gi, ((top, height), row) in enumerate(zip(unique, groups)):
        require(type(row['group_id']) is int and row['group_id'] == gi, 'Bank group order/ID mismatch.')
        require(row['TOP_native_mm'] == float(top) and row['HEIGHT_actual_mm'] == float(height),
                'Bank TOP/HEIGHT group mismatch.')
        raw_ids = row['command_ids']
        require(all(type(i) is int for i in raw_ids), 'Nonintegral command IDs.')
        ids = np.asarray(raw_ids, dtype=np.int64)
        expected = np.flatnonzero((a['z'] == top) & (a['height'] == height))
        require(np.array_equal(ids, expected), 'Incomplete, duplicate or wrong command IDs in group ' + str(gi))
        require(not seen[ids].any(), 'Duplicate positive-command ownership.')
        seen[ids] = True
        require(row['positive_commands'] == len(ids), 'Group positive-command count mismatch.')
        require(row['first_line'] == int(a['line'][ids[0]]) and row['last_line'] == int(a['line'][ids[-1]]),
                'Group line boundaries mismatch.')
        bottom, installed_top = float(top - height + tr[2]), float(top + tr[2])
        require(row['bottom_installed_mm'] == bottom and row['top_installed_mm'] == installed_top,
                'Group installed slab bounds mismatch.')
        require(type(row['eligible_whole_slab']) is bool and row['eligible_whole_slab'] == (bottom > maximum),
                'Group whole-slab eligibility mismatch.')
        geometry(row['full_footprint'])
    require(seen.all() and sum(r['positive_commands'] for r in groups) == n,
            'Incomplete positive-command partition.')
    return k, j, dict(config=cached.binding(config), bank=cached.binding(bank),
                     validated_positive_commands=n, validated_groups=len(groups),
                     geometry_rebuilt=False, projection_recomputed=False)


def validate_reports(config, bank, reports):
    k, j, summary = validate_bank(config, bank)
    rs = [read_json(path) for path in reports]
    require(all(type(r['view_index']) is int for r in rs), 'Nonintegral view index.')
    require(sorted(r['view_index'] for r in rs) == list(range(len(k['views']))),
            'Missing, duplicate or invalid view reports.')
    for r in rs:
        vi = r['view_index']
        name, elevation, azimuth = k['views'][vi]
        eye, u, v = cached.camera(elevation, azimuth)
        require(r['config'] == summary['config'] and r['bank'] == summary['bank'], 'View input binding mismatch.')
        require(r['producer'] == cached.binding(Path(cached.__file__)), 'View producer mismatch.')
        view = r['view']
        require(view['name'] == name and view['eye'] == eye.tolist()
                and view['u'] == u.tolist() and view['v'] == v.tolist(), 'View camera/label mismatch.')
        occ = geometry(view['full_eligible_slab_projection'])
        expected = [(t, p, 0, None) for t in k['thickness_probes_mm'] for p in k['poses']]
        controls = [(.0001, [0, 0, 0], e, 'positive_floor_epsilon') for e in k['epsilon_floor_controls_mm']]
        require(len(r['cases']) == len(expected) and len(r['controls']) == len(controls) + 1,
                'Incorrect finite case/control count.')
        for rows, tuples in ((r['cases'], expected), (r['controls'][:-1], controls)):
            for row, (thickness, pose, epsilon, control) in zip(rows, tuples):
                require(row['view'] == name and row['elevation'] == elevation and row['azimuth'] == azimuth,
                        'Case view labels mismatch.')
                require(row['thickness_mm'] == thickness and row['pose_dx_dy_dz_mm'] == pose
                        and row['epsilon_floor_mm'] == epsilon and row['control'] == control,
                        'Duplicate, missing or wrong finite thickness/pose/control tuple.')
                white = geometry(row['white'])
                expected_white, image, _ = cached.stock_white(
                    np.asarray(k['sheet_center_xy']) + pose[:2], k['sheet_xy_mm'],
                    np.asarray(k['image_center_xy']) + pose[:2], k['image_xy_mm'],
                    k['floor_z_mm'] + pose[2] + epsilon, thickness, u, v)
                require(white.wkb == expected_white.wkb, 'White-stock geometry disagrees with finite case.')
                missing = geometry(row['uncovered'])
                # Reconcile saved results with the loaded projection. This is
                # only the final 2D set operation, never a capsule/slab replay.
                expected_missing = white.difference(occ)
                require(missing.wkb == expected_missing.wkb,
                        'Uncovered WKB disagrees with white minus loaded occluder.')
                require(type(row['nominal_white_coverage_complete']) is bool
                        and row['nominal_white_coverage_complete'] == bool(missing.is_empty),
                        'Coverage flag disagrees with saved uncovered WKB.')
                require(row['image_projected_mm2'] == float(image.area), 'Image projection area mismatch.')
                require(row['image_occluded_mm2'] == float(image.intersection(occ).area)
                        and row['image_unoccluded_mm2'] == float(image.difference(occ).area),
                        'Image coverage areas disagree with loaded occluder.')
        removed = r['controls'][-1]
        require(removed['view'] == name and removed['control'] == 'enclosure_removed_expected_exposure',
                'Missing or mislabeled enclosure-removed control.')
        white = geometry(removed['white'])
        expected_white, _, _ = cached.stock_white(k['sheet_center_xy'], k['sheet_xy_mm'],
                                                  k['image_center_xy'], k['image_xy_mm'],
                                                  k['floor_z_mm'], k['thickness_probes_mm'][0], u, v)
        require(white.wkb == expected_white.wkb, 'Enclosure-removed stock mismatch.')
        require(type(removed['exposure_detected']) is bool and removed['exposure_detected'] == (not white.is_empty),
                'Enclosure-removed control flag disagrees with WKB.')
    summary.update(validated_views=len(rs), validated_cases=sum(len(r['cases']) for r in rs),
                   validated_controls=sum(len(r['controls']) for r in rs),
                   final_2D_differences_recomputed=True,
                   view_reports=[cached.binding(path) for path in reports])
    return summary


def run(phase, config, bank, output=None, view_index=None, reports=()):
    require(output is None or not Path(output).exists(), 'Preserve existing output.')
    if phase in ('combine', 'validate-reports'):
        summary = validate_reports(config, bank, reports)
    else:
        k, _, summary = validate_bank(config, bank)
        if phase == 'view':
            require(type(view_index) is int and 0 <= view_index < len(k['views']), 'Invalid fixed view index.')
    # Recheck the validated metadata snapshot immediately before frozen entry.
    for item in [summary['config'], summary['bank']] + summary.get('view_reports', []):
        cached.checked(item)
    if phase == 'view':
        require(output is not None, 'View output required.')
        cached.view(Path(config).resolve(), Path(bank).resolve(), view_index, Path(output).resolve())
    elif phase == 'combine':
        require(output is not None, 'Combine output required.')
        cached.combine(Path(config).resolve(), Path(bank).resolve(), [Path(p).resolve() for p in reports], Path(output).resolve())
    summary.update(validation_wrapper=cached.binding(Path(__file__)),
                   frozen_cached_helper=cached.binding(Path(cached.__file__)),
                   scope='Semantic/cache validation only; unchanged frozen v2 performs geometry. No physical, root, native mask or frame approval.',
                   print_authorized=False)
    if output is not None and phase in ('view', 'combine'):
        cached.write(Path(output) / 'WRAPPER-VALIDATION.json', summary)
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['validate-bank', 'validate-reports', 'view', 'combine'])
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--output', type=Path)
    p.add_argument('--view-index', type=int)
    p.add_argument('--reports', type=Path, nargs='*', default=[])
    a = p.parse_args()
    result = run(a.phase, a.config, a.bank, a.output, a.view_index, a.reports)
    print(json.dumps(result, indent=2, allow_nan=False))
