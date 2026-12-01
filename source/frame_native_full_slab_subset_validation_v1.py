#!/usr/bin/env python3
"""Conservative-subset contracts; frozen v1 and v2 remain unchanged."""
from pathlib import Path
import gzip, hashlib, json
import numpy as np
import shapely
import frame_native_full_slab_cache_validation_v1 as frozen
from frame_native_full_slab_cache_validation_v1 import require, geometry
from frame_native_full_slab_film_mask_cached_v2 import binding, checked, camera
import frame_native_full_slab_film_mask_cached_v2 as cached
from frame_native_oblique_film_mask import project_plane

SCHEMA = 'CONSERVATIVE_SUBSET_VIEW_V1'
FROZEN_VALIDATOR_SHA256 = 'd5e08ae684984abd3fce26d407022dec909bda6eaee572798f4551c267ab4951'

def bank_contract(config, bank):
    require(binding(Path(frozen.__file__))['sha256'] == FROZEN_VALIDATOR_SHA256, 'Frozen v1 validator changed.')
    return frozen.validate_bank(config, bank)

def verify_invalid_affine_witness(row, group, view):
    require(row['affine_image_valid'] is False and row['original_valid'] is True,
            'Omission requires a saved invalid affine image of a valid footprint.')
    require(row['source_footprint'] == group['full_footprint'], 'Omission source binding mismatch.')
    ink = geometry(group['full_footprint'])
    _, u, v = camera(view[1], view[2])
    actual = project_plane(ink, group['bottom_installed_mm'], u, v)
    raw = gzip.decompress(checked(row['raw_invalid_affine']).read_bytes())
    require(hashlib.sha256(raw).hexdigest() == row['raw_invalid_affine']['uncompressed_WKB_sha256'], 'Invalid witness hash mismatch.')
    witness = shapely.from_wkb(raw)
    require(not actual.is_valid and not witness.is_valid and actual.wkb == raw,
            'Unknown, valid or mismatched group omission is forbidden.')
    return row['raw_invalid_affine']

def validate_map(config, bank, k, j, path):
    path = Path(path).resolve(); m = json.loads(path.read_text())
    require(m['config'] == binding(config) and m['bank'] == binding(bank), 'Affine-map input mismatch.')
    checked(m['producer'])
    require(m.get('repair_performed') is False and m.get('geometry_or_native_regenerated') is False,
            'Affine map must retain original unmodified geometry.')
    ng = len(j['groups']); nv = len(k['views'])
    require(len(m['views']) == nv and len(m['rows']) == ng * nv, 'Incomplete affine map.')
    lookup = {}; omitted = {}
    for vi, view in enumerate(k['views']):
        name, e, az = view; eye, u, v = camera(e, az); vm = m['views'][vi]
        require(vm['view_index'] == vi and vm['name'] == name and vm['elevation'] == e and vm['azimuth'] == az
                and vm['eye'] == eye.tolist() and vm['u'] == u.tolist() and vm['v'] == v.tolist()
                and vm['all_groups'] == ng, 'Affine-map camera/group inventory mismatch.')
        ids = []
        for gi, g in enumerate(j['groups']):
            row = m['rows'][vi * ng + gi]
            require(type(row['group_id']) is int and row['group_id'] == gi and row['view_index'] == vi
                    and row['view'] == name, 'Unknown, duplicate or unordered affine-map group.')
            require(row['TOP_native_mm'] == g['TOP_native_mm'] and row['HEIGHT_actual_mm'] == g['HEIGHT_actual_mm']
                    and type(row['eligible']) is bool and row['eligible'] == g['eligible_whole_slab']
                    and row['source_footprint'] == g['full_footprint'] and row['original_valid'] is True
                    and type(row['affine_image_valid']) is bool, 'Affine-map group metadata mismatch.')
            lookup[(vi, gi)] = row
            if not row['affine_image_valid']:
                verify_invalid_affine_witness(row, g, view)
                if g['eligible_whole_slab']: ids.append(gi)
        require(vm['eligible_numerically_unprojectable_group_ids'] == ids, 'Affine omission list mismatch.')
        omitted[vi] = ids
    return m, lookup, omitted

def validate_case_reports(k, config_binding, bank_binding, rs, expected_producer):
    summary = {'config': config_binding, 'bank': bank_binding}
    for r in rs:
        vi = r['view_index']
        name, elevation, azimuth = k['views'][vi]
        eye, u, v = cached.camera(elevation, azimuth)
        require(r['config'] == summary['config'] and r['bank'] == summary['bank'], 'View input binding mismatch.')
        require(r['producer'] == expected_producer, 'View producer mismatch.')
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
    return dict(validated_views=len(rs), validated_cases=sum(len(r['cases']) for r in rs),
                validated_controls=sum(len(r['controls']) for r in rs), final_2D_differences_recomputed=True)


def records_contract(k, j, vi, records, omitted, lookup, reused=False):
    require(len(records) == len(j['groups']), 'Incomplete per-view group reconciliation.')
    projected = []; excluded = []; ineligible = []
    for gi, (g, r) in enumerate(zip(j['groups'], records)):
        require(r['group_id'] == gi and type(r['group_id']) is int
                and r['command_ids'] == g['command_ids'] and r['source_footprint'] == g['full_footprint'],
                'Wrong per-view group/positive-command ownership.')
        if not g['eligible_whole_slab']:
            require(r['status'] == 'INELIGIBLE_ORIGINAL_DEPTH_RULE', 'Ineligible group incorrectly used.')
            ineligible.append(gi)
        elif gi in omitted[vi]:
            require(not reused and r['status'] == 'OMITTED_WHOLE_INVALID_AFFINE'
                    and r['raw_invalid_affine'] == lookup[(vi, gi)]['raw_invalid_affine'], 'Wrong or unknown omission.')
            excluded.append(gi)
        else:
            require(r['status'] == ('REUSED_FROZEN_V2_FULL_VIEW' if reused else 'PROJECTED_UNCHANGED_SLAB'),
                    'Eligible valid group missing or silently omitted.')
            if not reused: geometry(r['projection'])
            projected.append(gi)
    require(excluded == omitted[vi], 'Missing declared whole-group omission.')
    return dict(all_group_ids=list(range(len(records))), projected_group_ids=projected,
                omitted_group_ids=excluded, ineligible_group_ids=ineligible)


def validate_subset_report(config, bank, affine_map, k, j, lookup, omitted, report, producer):
    require(report['schema'] == SCHEMA and report['producer'] == producer, 'Wrong subset schema/producer.')
    require(report['validation_producer'] == binding(Path(__file__)), 'Subset validation producer mismatch.')
    require(report['affine_map'] == binding(affine_map), 'Subset affine-map binding mismatch.')
    vi = report['view_index']; require(type(vi) is int and 0 <= vi < len(k['views']), 'Bad subset view index.')
    reused = report['projection_method'] == 'EXPLICIT_REUSE_FROZEN_V2_FULL_VIEW'
    require(reused or report['projection_method'] == 'CONSERVATIVE_WHOLE_GROUP_SUBSET', 'Unknown projection method.')
    if reused:
        require(omitted[vi] == [], 'Cannot reuse full view with numerical omissions.')
        old = json.loads(checked(report['reused_frozen_view_report']).read_text())
        validate_case_reports(k, binding(config), binding(bank), [old], binding(Path(cached.__file__)))
        require(old['view_index'] == vi and all(report[key] == old[key] for key in ('view', 'cases', 'controls')),
                'Reused raw view/stock results changed.')
    reconciliation = records_contract(k, j, vi, report['projection_records'], omitted, lookup, reused)
    require(report['group_reconciliation'] == reconciliation, 'Wrong declared subset reconciliation.')
    validate_case_reports(k, binding(config), binding(bank), [report], producer)
    return reconciliation
