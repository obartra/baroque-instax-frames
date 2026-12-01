#!/usr/bin/env python3
"""Inventory every actual native group; construct only selected Q12 footprints.

No source geometry changes, full upper bank, back projection or mask result.
Compact group ranges/hashes retain the complete command partition.
"""
from pathlib import Path
import argparse, gc, hashlib, json, time
import numpy as np
import shapely
import frame_native_full_slab_film_mask as slab
import frame_native_full_slab_film_mask_cached_v2 as cache

SCHEMA = 'FRAME_NATIVE_SELECTED_POSITIVE_BANK_PREPARE_V1'
PHYSICAL = ['room_mm', 'sheet_xy_mm', 'image_xy_mm', 'sheet_center_xy', 'image_center_xy',
            'poses', 'views', 'thickness_probes_mm', 'epsilon_floor_controls_mm', 'floor_z_mm']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def atom(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def run(config, out):
    start = time.monotonic()
    k = json.loads(config.read_text())
    require(k['schema'] == SCHEMA, 'Wrong selected-positive bank schema')
    release = json.loads(Path(k['root_release_path']).read_text())
    require(release['status'] == 'RELEASED' and release['config'] == slab.binding(config)
            and release['lease'] == k['lease'], 'Bound root storage release required')
    require(not out.exists(), 'Preserve prior bank outcomes')
    for key in ['actual_paths', 'parse_audit', 'canonical_handoff', 'retained_case_contract']:
        slab.checked(k[key])
    for ref in k['producer_dependencies'] + k['positive_source_bindings'] + k.get('additional_bindings', []):
        slab.checked(ref)
    old = json.loads(Path(k['retained_case_contract']['path']).read_text())
    require(all(old[x] == k[x] for x in PHYSICAL), 'Changed physical stock/view/pose contract')
    slab.validate_config({**k, 'declared_TOPs_mm': k['selected_TOPs_mm']})
    a = dict(np.load(k['actual_paths']['path'], allow_pickle=False))
    cache.validate_paths(a)
    n = len(a['line'])
    require(n == k['expected_all_commands'] and np.all(a['height'] > 0) and np.all(a['volume'] > 0),
            'Incomplete or nonpositive actual native inventory')
    unique = np.unique(np.column_stack([a['z'], a['height']]), axis=0)
    require(len(unique) == k['expected_all_groups'], 'Wrong complete TOP/HEIGHT count')
    mx = max([k['floor_z_mm'] + p[2] + t for p in k['poses'] for t in k['thickness_probes_mm']] +
             [k['floor_z_mm'] + eps + .0001 for eps in k['epsilon_floor_controls_mm']])
    tr = np.asarray(k['native_to_installed_translation_mm'], float)
    out.mkdir(parents=True)
    atom(out / 'FROZEN-INPUTS.json', dict(config=slab.binding(config), producer=slab.binding(__file__),
         paths=k['actual_paths'], parse_audit=k['parse_audit'], handoff=k['canonical_handoff'],
         source_bindings=k['positive_source_bindings'], unchanged_case_contract=k['retained_case_contract']))
    seen = np.zeros(n, bool)
    rows, selected = [], []
    for gi, (top, height) in enumerate(unique):
        ids = np.flatnonzero((a['z'] == top) & (a['height'] == height))
        require(not seen[ids].any(), 'Duplicate native command ownership')
        seen[ids] = True
        chosen = float(top) in k['selected_TOPs_mm']
        contiguous = bool(np.array_equal(ids, np.arange(ids[0], ids[-1] + 1)))
        row = dict(group_id=gi, TOP_native_mm=float(top), HEIGHT_actual_mm=float(height),
             bottom_installed_mm=float(top - height + tr[2]), top_installed_mm=float(top + tr[2]),
             positive_commands=len(ids), first_last_command_ids=[int(ids[0]), int(ids[-1])],
             command_ID_range_is_complete=contiguous, ordered_command_ID_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),
             first_line=int(a['line'][ids[0]]), last_line=int(a['line'][ids[-1]]), selected=chosen,
             eligible_whole_slab=bool(top - height + tr[2] > mx),
             tool_counts={str(t): int(np.count_nonzero(a['tool'][ids] == t)) for t in np.unique(a['tool'][ids])})
        if not contiguous or chosen:
            row['command_ids'] = ids.tolist()
        if chosen:
            require(row['eligible_whole_slab'] and row['tool_counts'] == {'0': len(ids)},
                    'Selected slabs must be complete eligible Gray groups')
            lines = [shapely.LineString(a['points'][a['offset'][i]:a['offset'][i + 1]] + tr[:2]) for i in ids]
            ink = shapely.union_all(shapely.buffer(lines, a['width'][ids] / 2, quad_segs=12))
            row['full_footprint'] = cache.savegeom(out, 'SELECTED-GRAY-GROUP-' + str(gi), ink)
            rows.append(row)
            atom(out / 'GROUP-PREFIX.json', rows)
            require(ink.is_valid, 'Invalid actual Q12 union; raw geometry retained, no repair')
            selected.append(gi)
            del lines, ink
            gc.collect()
        else:
            rows.append(row)
    require(seen.all() and sum(r['positive_commands'] for r in rows) == n, 'Incomplete complete native partition')
    require(sum(r['positive_commands'] for r in rows if r['selected']) == k['expected_selected_commands'],
            'Wrong complete selected command count')
    require([r['TOP_native_mm'] for r in rows if r['selected']] == k['selected_TOPs_mm'], 'Selected TOP mismatch')
    bank = dict(schema=SCHEMA, status='ALL_ACTUAL_GROUPS_INVENTORIED_ONLY_SELECTED_WHOLE_GRAY_FOOTPRINTS_NOT_MASK_RESULT',
         config=slab.binding(config), producer=slab.binding(__file__),
         canonical_inputs=dict(paths=k['actual_paths'], audit=k['parse_audit'], handoff=k['canonical_handoff']),
         actual_all_commands=n, actual_all_groups=len(unique), selected_commands=k['expected_selected_commands'],
         selected_group_ids=selected, all_groups=rows, unselected_group_ids=[r['group_id'] for r in rows if not r['selected']],
         maximum_tested_stock_Z_mm=mx, exact_math='Unchanged complete LineString commands, Q12 buffer(width/2), union_all; no ROI, cutoff, hull, repair, simplification or coordinate rounding.',
         full_native_frame_projection_claim=False, back_material_conservatively_omitted=True,
         all_unselected_higher_material_conservatively_omitted=True, seconds=time.monotonic() - start,
         adopted=False, print_authorized=False, publication_authorized=False)
    atom(out / 'COMPLETE-SELECTED-GRAY-BANK.json', bank)
    physical, stress, controls = [], [], []
    for vi, (name, elevation, azimuth) in enumerate(k['views']):
        for pi, pose in enumerate(k['poses']):
            physical.append(dict(case_id='physical-' + str(vi) + '-' + str(pi), view_index=vi, view_name=name,
                 pose_index=pi, pose=pose, thickness_mm=k['thickness_probes_mm'][0], kind='physical_nominal_fullstock'))
            for t, label in zip(k['thickness_probes_mm'][1:], ['bounded_thinner_stock', 'deliberate_thin_stress']):
                stress.append(dict(case_id=label + '-' + str(vi) + '-' + str(pi), view_index=vi, view_name=name,
                     pose_index=pi, pose=pose, thickness_mm=t, kind=label))
        for eps in k['epsilon_floor_controls_mm']:
            controls.append(dict(view_index=vi, kind='positive_floor_epsilon', epsilon_floor_mm=eps,
                                 thickness_mm=.0001, pose=[0, 0, 0]))
        controls.append(dict(view_index=vi, kind='enclosure_removed_expected_exposure',
                             pose=[0, 0, 0], thickness_mm=k['thickness_probes_mm'][0]))
    atom(out / 'FULL-CASE-CONTRACT.json', dict(schema='FRAME_NATIVE_SELECTED_POSITIVE_FULL_CASES_V1',
         selected_bank=slab.binding(out / 'COMPLETE-SELECTED-GRAY-BANK.json'), optical_config=slab.binding(config),
         all100_physical_cases=physical, all200_thinner_stress_cases=stress,
         all30_positive_epsilon_and_negative_enclosure_controls=controls,
         raw_evidence='All full WHITE/residual components retained without cutoff; subset residual is incomplete, not proven full-pair exposure.',
         no_views_run=True, print_authorized=False, publication_authorized=False))
    print(json.dumps(dict(bank=slab.binding(out / 'COMPLETE-SELECTED-GRAY-BANK.json'),
                         groups=len(rows), selected_commands=k['expected_selected_commands'], seconds=time.monotonic() - start)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    run(a.config.resolve(), a.output.resolve())
