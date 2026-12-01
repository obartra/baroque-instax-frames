#!/usr/bin/env python3
"""One fixed view of a subject-bound selected actual-native positive bank.

Reuses frozen Q12 slab/sweep/camera/WHITE math. A nonempty residual is incomplete
positive evidence. No area cutoff, repair, geometry generation or approval.
"""
from pathlib import Path
import argparse, collections, hashlib, json, resource, time
import numpy as np
import shapely
import frame_native_full_slab_film_mask as slab
import frame_native_full_slab_film_mask_cached_v2 as cache
from frame_native_oblique_film_mask import project_plane

SCHEMA = 'FRAME_NATIVE_SELECTED_POSITIVE_BANK_VIEW_V1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def atom(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def components(g):
    if g.is_empty:
        return []
    if hasattr(g, 'geoms'):
        return [r for part in g.geoms for r in components(part)]
    raw = shapely.to_wkb(g)
    return [dict(geom_type=g.geom_type, raw_component_WKB_sha256=hashlib.sha256(raw).hexdigest(),
                 area_mm2=float(g.area), length_mm=float(g.length), bounds=list(g.bounds))]


def case_inventory(k, c, fields):
    rows = {}
    for role, key in fields.items():
        rows[role] = c[key]
    require(set(rows) == {'physical', 'stress', 'controls'}, 'Exactly physical/stress/control case sets required')
    views = range(len(k['views']))
    def tuples(items):
        return collections.Counter((r['view_index'], tuple(r['pose']), r['thickness_mm']) for r in items)
    require(tuples(rows['physical']) == collections.Counter((vi, tuple(p), k['thickness_probes_mm'][0])
            for vi in views for p in k['poses']), 'Incomplete or changed physical Cartesian cases')
    require(tuples(rows['stress']) == collections.Counter((vi, tuple(p), t)
            for vi in views for t in k['thickness_probes_mm'][1:] for p in k['poses']),
            'Incomplete or changed separately named thinner/stress Cartesian cases')
    wanted = collections.Counter((vi, 'positive_floor_epsilon', eps, tuple([0, 0, 0]), .0001)
             for vi in views for eps in k['epsilon_floor_controls_mm'])
    wanted.update((vi, 'enclosure_removed_expected_exposure', 0, tuple([0, 0, 0]), k['thickness_probes_mm'][0])
                  for vi in views)
    actual = collections.Counter((r['view_index'], r['kind'], r.get('epsilon_floor_mm', 0),
                                  tuple(r['pose']), r['thickness_mm']) for r in rows['controls'])
    require(actual == wanted, 'Incomplete or changed controls')
    for role, items in rows.items():
        for r in items:
            vi = r['view_index']
            require(type(vi) is int and 0 <= vi < len(k['views']), 'Unknown view index')
            if 'view_name' in r:
                require(r['view_name'] == k['views'][vi][0], 'Case camera name changed')
            if 'pose_index' in r:
                require(r['pose'] == k['poses'][r['pose_index']], 'Case pose index changed')
    return rows


def run(config, vi, out):
    start = time.monotonic()
    require(not out.exists(), 'Preserve previous view outcomes')
    cfg = json.loads(config.read_text())
    require(cfg['schema'] == SCHEMA, 'Wrong generic selected-positive-view schema')
    for ref in cfg['dependencies']:
        slab.checked(ref)
    bank_path, optical_path, case_path = [slab.checked(cfg[x]) for x in ('selected_bank', 'optical_config', 'case_contract')]
    bank = json.loads(bank_path.read_text())
    k = json.loads(optical_path.read_text())
    c = json.loads(case_path.read_text())
    require(bank['config'] == cfg['optical_config'], 'Bank belongs to another optical subject')
    require(c['selected_bank'] == cfg['selected_bank'] and c['optical_config'] == cfg['optical_config'],
            'Cases belong to another subject/bank')
    require(0 <= vi < len(k['views']), 'Unknown fixed view')
    slab.validate_config({**k, 'declared_TOPs_mm': k['selected_TOPs_mm']})
    for ref in bank['canonical_inputs'].values():
        slab.checked(ref)
    groups = bank[cfg['bank_rows_key']]
    require([r['group_id'] for r in groups] == list(range(bank['actual_all_groups'])), 'Incomplete ordered group inventory')
    require(sum(r['positive_commands'] for r in groups) == bank['actual_all_commands'], 'Incomplete native command inventory')
    selected = [r for r in groups if r['selected']]
    require([r['group_id'] for r in selected] == bank['selected_group_ids'], 'Changed selected groups')
    require(sum(r['positive_commands'] for r in selected) == bank['selected_commands'], 'Changed selected commands')
    cases = case_inventory(k, c, cfg['case_fields'])
    max_stock = max([k['floor_z_mm'] + r['pose'][2] + r.get('epsilon_floor_mm', 0) + r['thickness_mm']
                     for items in cases.values() for r in items])
    require(max_stock == bank['maximum_tested_stock_Z_mm'], 'Bank/case stock-depth bound changed')
    out.mkdir(parents=True)
    inputs = dict(config=slab.binding(config), selected_bank=cfg['selected_bank'], optical_config=cfg['optical_config'],
                  case_contract=cfg['case_contract'], producer=slab.binding(__file__), view_index=vi)
    atom(out / 'FROZEN-INPUTS.json', inputs)
    name, elevation, azimuth = k['views'][vi]
    eye, u, v = slab.camera(elevation, azimuth)
    phase = 'selected_actual_slab_projection'
    projection_rows, projections = [], []
    try:
        for row in selected:
            ink = cache.loadgeom(row['full_footprint'])
            require(ink.is_valid and row['eligible_whole_slab'] and row['bottom_installed_mm'] > max_stock,
                    'Invalid footprint or failed whole-slab positivity premise')
            affine = project_plane(ink, row['bottom_installed_mm'], u, v)
            if not affine.is_valid:
                witness = cache.savegeom(out, 'RAW-INVALID-AFFINE-' + str(row['group_id']), affine)
                atom(out / 'RAW-AFFINE-FAILURE.json', dict(group_id=row['group_id'], raw_invalid_affine=witness,
                     source_footprint=row['full_footprint'], no_repair=True))
                raise ValueError('Numerically invalid affine image; raw witness retained, no repair/omission')
            projection = slab.project_slab(ink, row['bottom_installed_mm'], row['top_installed_mm'], u, v, max_stock)
            if not projection.is_valid:
                cache.savegeom(out, 'RAW-INVALID-SWEEP-' + str(row['group_id']), projection)
                raise ValueError('Numerically invalid sweep; raw witness retained, no repair/omission')
            projections.append(projection)
            projection_rows.append(dict(group_id=row['group_id'], source_footprint=row['full_footprint'],
                 positive_commands=row['positive_commands'], bottom_installed_mm=row['bottom_installed_mm'],
                 top_installed_mm=row['top_installed_mm'], raw_projection_WKB_sha256=hashlib.sha256(shapely.to_wkb(projection)).hexdigest(),
                 area_mm2=float(projection.area), atomic_components=len(components(projection))))
        occ = shapely.union_all(projections)
        occ_ref = cache.savegeom(out, 'ACTUAL-SELECTED-SLAB-OCCLUDER', occ)
        require(occ.is_valid, 'Invalid selected-positive union; raw union retained')
        phase = 'unchanged_full_WHITE_case_differences'
        evaluated = {}
        for role, items in cases.items():
            evaluated[role] = []
            for index, row in enumerate(r for r in items if r['view_index'] == vi):
                p = row['pose']
                white, image, _ = slab.stock_white(np.asarray(k['sheet_center_xy']) + p[:2], k['sheet_xy_mm'],
                     np.asarray(k['image_center_xy']) + p[:2], k['image_xy_mm'],
                     k['floor_z_mm'] + p[2] + row.get('epsilon_floor_mm', 0), row['thickness_mm'], u, v)
                removed = row['kind'] == 'enclosure_removed_expected_exposure'
                effective = shapely.Polygon() if removed else occ
                residual = white.difference(effective)
                prefix = role.upper() + '-' + str(index)
                white_ref = cache.savegeom(out, prefix + '-WHITE', white)
                residual_ref = cache.savegeom(out, prefix + '-RESIDUAL', residual)
                require(white.is_valid and residual.is_valid, 'Invalid WHITE/difference; raw geometries retained')
                evaluated[role].append(dict(declared_case=row, white=white_ref, residual=residual_ref,
                     all_literal_residual_components=components(residual), no_component_area_cutoff=True,
                     positive_subset_covers_full_WHITE=bool(residual.is_empty),
                     removed_enclosure_exposure_detected=bool(not residual.is_empty) if removed else None,
                     image_projected_mm2=float(image.area), image_occluded_mm2=float(image.intersection(effective).area),
                     image_unoccluded_mm2=float(image.difference(effective).area)))
        result = dict(schema=SCHEMA, status='ACTUAL_SELECTED_POSITIVE_FRONT_VIEW_COMPLETE_PENDING_PAIR_OR_FURTHER_MATERIAL_IF_RESIDUAL',
             **inputs, view=dict(name=name, elevation=elevation, azimuth=azimuth, eye=eye.tolist(), u=u.tolist(), v=v.tolist()),
             selected_projections=projection_rows, selected_slab_occluder=occ_ref, evaluated=evaluated,
             physical_cases=len(evaluated['physical']), physical_subset_covered=sum(r['positive_subset_covers_full_WHITE'] for r in evaluated['physical']),
             stress_cases=len(evaluated['stress']), controls=len(evaluated['controls']),
             unselected_group_ids=bank['unselected_group_ids'], whole_matching_back_conservatively_omitted=True,
             full_native_projection_claim=False, residual_is_proven_full_pair_exposure=False,
             no_repair_or_area_cutoff=True, seconds=time.monotonic() - start,
             RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, adopted=False,
             print_authorized=False, publication_authorized=False)
        atom(out / 'REPORT.json', result)
        return result
    except BaseException as exc:
        atom(out / 'RAW-STAGE-FAILURE.json', dict(**inputs, phase=phase, error=repr(exc), no_repair=True,
             no_automatic_retry=True, completed_projection_rows=projection_rows,
             print_authorized=False, publication_authorized=False))
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--view-index', required=True, type=int)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    r = run(a.config.resolve(), a.view_index, a.output.resolve())
    print(json.dumps(dict(view=r['view']['name'], physical_covered=r['physical_subset_covered'],
                         physical_cases=r['physical_cases'], seconds=r['seconds'])))
