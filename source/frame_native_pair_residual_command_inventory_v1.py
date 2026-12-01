#!/usr/bin/env python3
"""Conservative actual FRONT/BACK command selection, never occluding geometry.

Uses unchanged outward full-polyline WIDTH/HEIGHT box arithmetic. BACK moves
with each physical stock dz. No role, component, HEIGHT or area exclusion for
the back; subsequent actual positive-depth geometry remains a separate stage.
"""
from pathlib import Path
import argparse, gc, hashlib, json, time
import numpy as np
import shapely
from frame_native_oblique_film_mask import binding, checked, camera
from frame_native_full_slab_film_mask_cached_v2 import loadgeom
from frame_native_residual_command_positive_subset_v1 import fullpoint_boxes, signed_box_projection

SCHEMA = 'FRAME_NATIVE_PAIR_RESIDUAL_COMMAND_INVENTORY_V1'


def atom(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def inspect_owner(owner, domains, eye, u, v, represented_TOPs):
    with np.load(checked(owner['paths']), allow_pickle=False) as z:
        a = {key: z[key] for key in ['points', 'offset', 'z', 'height', 'width', 'line']}
    n = len(a['line'])
    assert n == owner['expected_commands'] and np.all(np.diff(a['line']) > 0)
    pairs = np.unique(np.column_stack([a['z'], a['height']]), axis=0)
    assert len(pairs) == owner['expected_groups']
    represented = np.isin(a['z'], represented_TOPs)
    selected, bbox_tested, geometry_touches = [np.zeros(n, bool) for _ in range(3)]
    per_case, pads = [], []
    translation = np.asarray(owner['native_to_installed_translation_mm'], float)
    cache = {}
    for domain in domains:
        dz = domain['pose'][2] if owner['moves_with_stock_dz'] else 0.
        if dz not in cache:
            tr = translation + [0, 0, dz]
            lo, hi, pad = fullpoint_boxes(a['points'], a['offset'], a['width'], a['z'], a['height'], tr)
            ul, uh = signed_box_projection(lo, hi, np.stack([u, v]))
            cache[dz] = (ul, uh)
            pads.append(pad)
            del lo, hi
        ul, uh = cache[dz]
        g = domain['geometry']
        x0, y0, x1, y1 = g.bounds
        candidate = ~represented & (ul[:, 0] <= x1) & (uh[:, 0] >= x0) & (ul[:, 1] <= y1) & (uh[:, 1] >= y0)
        ids = np.flatnonzero(candidate)
        case_hit = np.zeros(n, bool)
        shapely.prepare(g)
        for start in range(0, len(ids), 16384):
            q = ids[start:start + 16384]
            boxes = shapely.box(ul[q, 0], ul[q, 1], uh[q, 0], uh[q, 1])
            case_hit[q] = shapely.intersects(g, boxes)
        bbox_tested |= candidate
        geometry_touches |= case_hit
        selected |= case_hit
        per_case.append(dict(case_index=domain['case_index'], stock_pose=domain['pose'], back_dz=dz,
             candidates=int(candidate.sum()), actual_commands_selected=int(case_hit.sum())))
    ids = np.flatnonzero(selected)
    rows = []
    seen = np.zeros(n, bool)
    for gi, (top, height) in enumerate(pairs):
        q = np.flatnonzero((a['z'] == top) & (a['height'] == height))
        assert not seen[q].any()
        seen[q] = True
        rows.append(dict(group_id=gi, TOP_native_mm=float(top), HEIGHT_actual_mm=float(height),
             commands=len(q), command_ID_sha256=hashlib.sha256(q.tobytes()).hexdigest(),
             first_last_command_ids=[int(q[0]), int(q[-1])], represented_commands=int(represented[q].sum()),
             selected_commands=int(selected[q].sum())))
    payload = dict(selected_command_ids=ids, selected_gcode_lines=a['line'][ids],
         represented_flags_packed=np.packbits(represented, bitorder='little'),
         projected_domain_bbox_candidate_flags_packed=np.packbits(bbox_tested, bitorder='little'),
         exact_domain_intersection_flags_packed=np.packbits(geometry_touches, bitorder='little'),
         selected_flags_packed=np.packbits(selected, bitorder='little'))
    report = dict(paths=owner['paths'], canonical_handoff=owner['canonical_handoff'], source=owner['source'],
         all_actual_commands=n, all_TOP_HEIGHT_groups=len(pairs), all_command_ids_partitioned=bool(seen.all()),
         represented_commands=int(represented.sum()), selected_commands=len(ids), selected_IDs_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),
         per_case=per_case, groups=rows, numerical_outward_pads_mm=pads,
         native_to_installed_translation_mm=translation.tolist(), moves_with_stock_dz=owner['moves_with_stock_dz'],
         selection_is_opaque_material=False, actual_positive_depth_geometry_projection='PENDING',
         no_role_HEIGHT_component_area_exclusion=True, all_complete_selected_commands_retained_by_canonical_ID=True)
    assert seen.all() and not np.any(selected & represented)
    del a, cache
    gc.collect()
    return report, payload


def run(config, out):
    started = time.monotonic()
    k = json.loads(config.read_text())
    assert k['schema'] == SCHEMA and not out.exists()
    release = json.loads(Path(k['root_release_path']).read_text())
    assert release['status'] == 'RELEASED' and release['config'] == binding(config) and release['lease'] == k['lease']
    for ref in k['bindings']:
        checked(ref)
    view = json.loads(checked(k['view_report']).read_text())
    assert view['view_index'] == k['view_index'] and not view['missing_cases']
    optical = json.loads(checked(k['optical_config']).read_text())
    eye, u, v = camera(*optical['views'][k['view_index']][1:])
    assert view['view']['eye'] == eye.tolist() and view['view']['u'] == u.tolist() and view['view']['v'] == v.tolist()
    domains = []
    assert len(view['evaluated']['physical']) == len(optical['poses'])
    for index, row in enumerate(view['evaluated']['physical']):
        case = row['declared_case']
        assert case['pose'] == optical['poses'][index] and case['thickness_mm'] == 1.16
        g = loadgeom(row['residual'])
        assert g.is_valid and g.is_empty == row['positive_subset_covers_full_WHITE']
        if not g.is_empty:
            domains.append(dict(case_index=index, pose=case['pose'], geometry=g, residual=row['residual']))
    assert domains
    out.mkdir(parents=True)
    atom(out / 'FROZEN-INPUTS.json', dict(config=binding(config), producer=binding(__file__), view_report=k['view_report'],
         required_physical_domains=[{key: r[key] for key in ['case_index', 'pose', 'residual']} for r in domains],
         diagnostic_controls_drive_selection=False, stress_cases_drive_selection=False))
    report, arrays = {}, {}
    for label in ['front', 'back']:
        row, payload = inspect_owner(k[label], domains, eye, u, v,
             k['represented_front_TOPs_mm'] if label == 'front' else [])
        report[label] = row
        arrays.update({label + '_' + key: val for key, val in payload.items()})
    np.savez_compressed(out / 'ACTUAL-COMPLETE-COMMAND-SELECTION.npz', **arrays)
    result = dict(schema=SCHEMA, status='ALL_CURRENT_FRONT_BACK_COMMANDS_INVENTORIED_CONSERVATIVE_SELECTED_IDS_NO_NEW_MATERIAL',
         config=binding(config), producer=binding(__file__), view_report=k['view_report'],
         selection=binding(out / 'ACTUAL-COMPLETE-COMMAND-SELECTION.npz'), owners=report,
         command_geometry_source='Each selected ID denotes the COMPLETE unchanged actual polyline, WIDTH, TOP, HEIGHT, role/tool/order in bound durable canonical NPZ; no duplicate dense XYZ/UV arrays.',
         box_selection_math=k['interval_selector'], boxes_never_occlude=True,
         controls_or_stress_drive_selection=False, no_area_cutoff_or_geometry_change=True,
         higher_front_and_all_back_positive_depth_projection='PENDING',
         seconds=time.monotonic() - started, adopted=False, print_authorized=False, publication_authorized=False)
    atom(out / 'RAW-RESULT-BEFORE-FINAL-ASSERTIONS.json', result)
    assert all(r['all_command_ids_partitioned'] for r in report.values())
    atom(out / 'REPORT.json', result)
    print(json.dumps(dict(front_selected=report['front']['selected_commands'],
                         back_selected=report['back']['selected_commands'], seconds=result['seconds'])))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    run(a.config.resolve(), a.output.resolve())
